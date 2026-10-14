"""Read-only allowlisted observer for the isolated Oberon development provider."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess
from operational_constraints import seal,NAMESPACE,VERSION
from maas_live import validate_profile

SERVER='https://api.oberon.fm2aihpcsed.com:6443'
ACTOR='system:serviceaccount:folsom-agent-testbed:maas-access-client'

def sanitized(item):
    m=item['metadata'];kind=item['kind'];data={'kind':kind}
    if kind=='ResourceQuota':data.update(hard=item.get('status',{}).get('hard',{}),used=item.get('status',{}).get('used',{}),declared_hard=item['spec']['hard'])
    elif kind=='Deployment':data.update(generation=m['generation'],observed_generation=item.get('status',{}).get('observedGeneration'),available_replicas=item.get('status',{}).get('availableReplicas',0))
    elif kind=='Pod':data.update(image_ids=[c['imageID'] for c in item.get('status',{}).get('containerStatuses',[])],node=item['spec'].get('nodeName'),resources=[c.get('resources',{}) for c in item['spec']['containers']])
    else:raise ValueError('unapproved resource kind')
    return {'resource_uid':m['uid'],'resource_version':m['resourceVersion'],'name':m['name'],'data':data}

def collect(kubeconfig,api_ca,profile):
    validate_profile(profile)
    if profile['id']!='granite-8b-w8a8-cpu' or profile['namespace']!=NAMESPACE:raise ValueError('unapproved observer profile')
    prefix=['oc','--kubeconfig='+str(kubeconfig),'--insecure-skip-tls-verify=false','--certificate-authority='+str(api_ca),'--request-timeout=30s']
    def get(args):
        r=subprocess.run(prefix+args,capture_output=True,text=True,timeout=45)
        if r.returncode:raise ValueError('observer operation failed')
        return r.stdout
    config=json.loads(get(['config','view','--minify','-o','json']))
    if config['clusters'][0]['cluster']['server']!=SERVER:raise ValueError('unapproved API endpoint')
    identity=get(['whoami']).strip();start=datetime.now(timezone.utc).isoformat()
    objects=json.loads(get(['get','deployment/granite8b-provider','resourcequota/evaluation-budget','pod/'+profile['pod'],'-n',NAMESPACE,'-o','json']))['items']
    when=datetime.now(timezone.utc).isoformat();ca_sha=hashlib.sha256(Path(api_ca).read_bytes()).hexdigest();receipts=[]
    for i,item in enumerate(objects):
        if item['metadata']['namespace']!=NAMESPACE:raise ValueError('unexpected namespace')
        if item['kind']=='Pod' and item['metadata']['uid']!=profile['pod_uid']:raise ValueError('provider identity drift')
        receipts.append(seal({'id':'OBS-'+str(i+1),'namespace':NAMESPACE,'observed_at':when,'collector_identity':identity,'tls_verified':True,'api_server':SERVER,'ca_sha256':ca_sha,**sanitized(item)}))
    review=subprocess.run(prefix+['auth','can-i','create','pods','--as='+ACTOR,'-n',NAMESPACE],capture_output=True,text=True,timeout=45)
    if review.returncode not in (0,1) or review.stdout.strip() not in ('yes','no'):raise ValueError('permission review unavailable')
    receipts.append(seal({'id':'OBS-4','namespace':NAMESPACE,'observed_at':datetime.now(timezone.utc).isoformat(),'collector_identity':identity,'tls_verified':True,'api_server':SERVER,'ca_sha256':ca_sha,'resource_uid':None,'resource_version':None,'data':{'kind':'PermissionReview','subject':ACTOR,'verb':'create','resource':'pods','namespace':NAMESPACE,'allowed':review.stdout.strip()=='yes'}}))
    return {'schema_version':'folsom.operational-observer/v1','observed_at':datetime.now(timezone.utc).isoformat(),'collection_started_at':start,'namespace':NAMESPACE,'receipts':receipts,'collector_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'read_only':True,'authority_reviews_persisted':False,'trust_bootstrap':'API CA acquired using the existing authorized session; no independent out-of-band CA attestation','producer_receipts_signed':False,'authorizes_execution':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--kubeconfig',required=True);p.add_argument('--api-ca',required=True);p.add_argument('--profile',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();r=collect(a.kubeconfig,a.api_ca,json.loads(a.profile.read_text()))
    with a.output.open('x') as f:f.write(json.dumps(r,indent=2)+'\n')
    print({'read_only':True,'observations':len(r['receipts']),'tls_verified':all(x['tls_verified'] for x in r['receipts'])})
