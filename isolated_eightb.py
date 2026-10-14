"""Isolated Red Hat 8B CPU development provider; not product certification.
Secrets are provisioned separately and never serialized by this module.
"""
import json
NAMESPACE='folsom-model-eval'
MODEL_REPO='RedHatAI/granite-3.1-8b-instruct-quantized.w8a8'
MODEL_REVISION='06ec9a3aa99ae8825f3aa5b2f10d2da722adbc43'
IMAGE='registry.redhat.io/rhaii/vllm-cpu-rhel9@sha256:cf6577f6d526561651df5390aad916c53820a18a1659e3fb39c1c5a62aef0e3c'
WEIGHTS={'model-00001-of-00002.safetensors':(4987211416,'f5d9a5d1fd7f74e1e051f812a50107fe389f0074a39a00c84874357d1b7ce106'),'model-00002-of-00002.safetensors':(3791254528,'a1db6624e95fb3f2379b6b26bf18d5b4f2238c23a5b17a6520969cf07afe147f')}

def build_manifest():
    def obj(api,kind,name,spec=None,**extra):
        r={'apiVersion':api,'kind':kind,'metadata':{'name':name,'namespace':NAMESPACE,'labels':{'governed-agent-fabric':'isolated-eightb'}}}
        if spec is not None:r['spec']=spec
        r.update(extra);return r
    ns={'apiVersion':'v1','kind':'Namespace','metadata':{'name':NAMESPACE,'labels':{'governed-agent-fabric':'isolated-model-eval'}}}
    quota=obj('v1','ResourceQuota','evaluation-budget',{'hard':{'requests.cpu':'12','limits.cpu':'16','requests.memory':'28Gi','limits.memory':'36Gi','pods':'6','persistentvolumeclaims':'1','requests.storage':'20Gi'}})
    pvc=obj('v1','PersistentVolumeClaim','granite8b-model',{'accessModes':['ReadWriteOnce'],'storageClassName':'nfs-storage','resources':{'requests':{'storage':'20Gi'}}})
    fetch='''import json,hashlib,os
from pathlib import Path
from huggingface_hub import snapshot_download
repo=REPO;revision=REVISION;weights=WEIGHTS
root=Path('/models/granite8b')
snapshot_download(repo_id=repo,revision=revision,local_dir=str(root),allow_patterns=['*.json','*.safetensors','*.txt','README.md','recipe.yaml'],max_workers=2)
hashes={}
for p in sorted(root.iterdir()):
 if p.is_file():
  h=hashlib.sha256()
  with p.open('rb') as f:
   for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
  hashes[p.name]={'size':p.stat().st_size,'sha256':h.hexdigest()}
for name,(size,sha) in weights.items():
 if hashes.get(name)!={'size':size,'sha256':sha}:raise ValueError('file mismatch')
receipt={'repository':repo,'revision':revision,'weight_hashes_verified':True,'files':hashes}
(root/'artifact-receipt.json').write_text(json.dumps(receipt,indent=2))
print('MODEL_ARTIFACT='+json.dumps(receipt),flush=True)
'''.replace('REPO',repr(MODEL_REPO)).replace('REVISION',repr(MODEL_REVISION)).replace('WEIGHTS',repr(WEIGHTS))
    cm=obj('v1','ConfigMap','granite8b-fetch',data={'fetch.py':fetch},immutable=True)
    safety={'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']},'runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}}
    job=obj('batch/v1','Job','granite8b-fetch',{'backoffLimit':0,'activeDeadlineSeconds':3600,'template':{'metadata':{'labels':{'role':'model-fetch'}},'spec':{'restartPolicy':'Never','automountServiceAccountToken':False,'containers':[{'name':'fetch','image':IMAGE,'command':['python','/scripts/fetch.py'],'resources':{'requests':{'cpu':'500m','memory':'1Gi'},'limits':{'cpu':'1','memory':'2Gi'}},'securityContext':safety,'env':[{'name':'HF_HOME','value':'/tmp/hf'},{'name':'HF_HUB_OFFLINE','value':'0'},{'name':'TRANSFORMERS_OFFLINE','value':'0'},{'name':'HF_HUB_DISABLE_XET','value':'1'},{'name':'HF_HUB_DISABLE_PROGRESS_BARS','value':'1'}],'volumeMounts':[{'name':'models','mountPath':'/models'},{'name':'scripts','mountPath':'/scripts','readOnly':True},{'name':'tmp','mountPath':'/tmp'}]}],'volumes':[{'name':'models','persistentVolumeClaim':{'claimName':'granite8b-model'}},{'name':'scripts','configMap':{'name':'granite8b-fetch'}},{'name':'tmp','emptyDir':{}}]}}})
    args=['/models/granite8b','--served-model-name','granite-8b-w8a8-cpu','--host','0.0.0.0','--port','8080','--dtype','bfloat16','--max-model-len','2048','--max-num-seqs','1','--enforce-eager','--no-async-scheduling','--max-num-batched-tokens','2048','--no-enable-chunked-prefill']
    env=[{'name':k,'value':v} for k,v in {'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','VLLM_CPU_KVCACHE_SPACE':'4','VLLM_CPU_OMP_THREADS_BIND':'136,137,138,139,140,141,142,143','OMP_NUM_THREADS':'8','VLLM_NO_USAGE_STATS':'1'}.items()]+[{'name':'VLLM_API_KEY','valueFrom':{'secretKeyRef':{'name':'granite8b-api','key':'key'}}}]
    dep=obj('apps/v1','Deployment','granite8b-provider',{'replicas':1,'strategy':{'type':'Recreate'},'selector':{'matchLabels':{'app':'granite8b-provider'}},'template':{'metadata':{'labels':{'app':'granite8b-provider','role':'model-provider'}},'spec':{'automountServiceAccountToken':False,'containers':[{'name':'model-server','image':IMAGE,'command':['vllm','serve'],'args':args,'env':env,'ports':[{'containerPort':8080}],'resources':{'requests':{'cpu':'8','memory':'24Gi'},'limits':{'cpu':'8','memory':'32Gi'}},'securityContext':safety,'volumeMounts':[{'name':'models','mountPath':'/models','readOnly':True},{'name':'shm','mountPath':'/dev/shm'},{'name':'tmp','mountPath':'/tmp'}],'startupProbe':{'tcpSocket':{'port':8080},'periodSeconds':10,'failureThreshold':120},'readinessProbe':{'tcpSocket':{'port':8080},'periodSeconds':10}}],'volumes':[{'name':'models','persistentVolumeClaim':{'claimName':'granite8b-model'}},{'name':'shm','emptyDir':{'medium':'Memory','sizeLimit':'4Gi'}},{'name':'tmp','emptyDir':{}}]}}})
    svc=obj('v1','Service','granite8b-provider',{'selector':{'app':'granite8b-provider'},'ports':[{'port':80,'targetPort':8080}]})
    deny=obj('networking.k8s.io/v1','NetworkPolicy','default-deny',{'podSelector':{},'policyTypes':['Ingress','Egress']})
    fetch_np=obj('networking.k8s.io/v1','NetworkPolicy','model-fetch-egress',{'podSelector':{'matchLabels':{'role':'model-fetch'}},'policyTypes':['Egress'],'egress':[{'ports':[{'protocol':'TCP','port':443}]},{'ports':[{'protocol':p,'port':port} for p in ['TCP','UDP'] for port in [53,5353]]}]})
    ingress=obj('networking.k8s.io/v1','NetworkPolicy','provider-ingress',{'podSelector':{'matchLabels':{'role':'model-provider'}},'policyTypes':['Ingress'],'ingress':[{'from':[{'namespaceSelector':{'matchLabels':{'kubernetes.io/metadata.name':'openshift-ingress'}},'podSelector':{'matchLabels':{'gateway.networking.k8s.io/gateway-name':'maas-default-gateway'}}}],'ports':[{'protocol':'TCP','port':8080}]}]})
    return {'apiVersion':'v1','kind':'List','items':[ns,quota,pvc,cm,deny,fetch_np,ingress,job,dep,svc]}

if __name__=='__main__':print(json.dumps(build_manifest(),indent=2))

def build_access_manifest():
    actor='system:serviceaccount:folsom-agent-testbed:maas-access-client';alias='folsom-granite8b'
    def resource(kind,name,ns,spec,annotations=None):
        r={'apiVersion':'maas.opendatahub.io/v1alpha1','kind':kind,'metadata':{'name':name,'namespace':ns,'labels':{'governed-agent-fabric':'isolated-eightb'}},'spec':spec}
        if annotations:r['metadata']['annotations']=annotations
        return r
    return {'apiVersion':'v1','kind':'List','items':[
        resource('ExternalModel',alias,'folsom-agent-testbed',{'provider':'openai','targetModel':'granite-8b-w8a8-cpu','endpoint':'granite8b-provider.'+NAMESPACE+'.svc.cluster.local','credentialRef':{'name':'gaf-granite8b-upstream'}},{'maas.opendatahub.io/port':'80','maas.opendatahub.io/tls':'false'}),
        resource('MaaSModelRef',alias,'folsom-agent-testbed',{'modelRef':{'kind':'ExternalModel','name':alias}}),
        resource('MaaSAuthPolicy','gaf-granite8b-access','models-as-a-service',{'modelRefs':[{'name':alias,'namespace':'folsom-agent-testbed'}],'subjects':{'groups':[],'users':[actor]},'meteringMetadata':{'organizationId':'folsom-testbed','costCenter':'isolated-eightb'}}),
        resource('MaaSSubscription','folsom-granite8b-pilot','models-as-a-service',{'owner':{'groups':[],'users':[actor]},'modelRefs':[{'name':alias,'namespace':'folsom-agent-testbed','tokenRateLimits':[{'limit':2048,'window':'1m'}]}],'priority':10})]}

def credential_contract():
    """Secret descriptors only: callers provide values outside frozen manifests."""
    return {
        'serving':{'namespace':NAMESPACE,'name':'granite8b-api','data_field':'key','labels':{}},
        'upstream':{'namespace':'folsom-agent-testbed','name':'gaf-granite8b-upstream','data_field':'api-key','labels':{'inference.llm-d.ai/ipp-managed':'true','inference.networking.k8s.io/bbr-managed':'true'}}
    }
