"""Native TLS overlay for only the pinned testbed provider."""
import json
from pathlib import Path
from model_manifest import build as baseline

def build():
    items=[x for x in baseline('folsom-agent-testbed','nfs-storage')['items'] if x['kind'] in ('Deployment','Service')]
    for x in items:
        if x['kind']=='Service':
            x['metadata']['annotations']={'service.beta.openshift.io/serving-cert-secret-name':'granite-provider-tls'}
            x['spec']['ports']=[{'name':'https','port':443,'targetPort':8080},{'name':'https-provider','port':8080,'targetPort':8080}]
        else:
            p=x['spec']['template']['spec'];c=p['containers'][0]
            c['args'][c['args'].index('--max-num-seqs')+1]='1'
            c['args']+=['--enforce-eager','--no-async-scheduling','--max-num-batched-tokens','512']
            c['args']+=['--ssl-keyfile','/provider-tls/tls.key','--ssl-certfile','/provider-tls/tls.crt']
            c['ports'][0]['name']='https'
            for key in ('readinessProbe','startupProbe'):c[key]['httpGet']['scheme']='HTTPS'
            c['volumeMounts'].append({'name':'provider-tls','mountPath':'/provider-tls','readOnly':True})
            p['volumes'].append({'name':'provider-tls','secret':{'secretName':'granite-provider-tls','defaultMode':288}})
    return {'apiVersion':'v1','kind':'List','items':items}

if __name__=='__main__':
    Path(__file__).with_name('deploy').joinpath('provider-tls.json').write_text(json.dumps(build(),indent=2)+'\n')
