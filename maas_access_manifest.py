"""Isolated MaaS provider and bounded access declarations; no credentials."""
import json
from pathlib import Path

NS='folsom-agent-testbed'
USER='system:serviceaccount:'+NS+':maas-access-client'

def build(site="oberon"):
    if site not in ("oberon","flightpath"):raise ValueError("unknown testbed site")
    def obj(kind,name,spec=None,api='maas.opendatahub.io/v1alpha1'):
        x={'apiVersion':api,'kind':kind,'metadata':{'name':name,'namespace':NS,'labels':{'folsom-agent-testbed':'maas-access'}}}
        if spec is not None:x['spec']=spec
        return x
    sa=obj('ServiceAccount','maas-access-client',api='v1');sa['automountServiceAccountToken']=False
    model=obj('ExternalModel','folsom-granite',{'provider':'openai','targetModel':'granite-2b-cpu','endpoint':'granite-provider.'+NS+'.svc.cluster.local','credentialRef':{'name':'model-upstream-credential'}})
    model['metadata']['annotations']={'maas.opendatahub.io/port':'8080','maas.opendatahub.io/tls':'false'}
    if site=='flightpath':model['metadata']['annotations']={'maas.opendatahub.io/port':'443','maas.opendatahub.io/tls':'true'}
    ref=obj('MaaSModelRef','folsom-granite',{'modelRef':{'kind':'ExternalModel','name':'folsom-granite'}})
    auth=obj('MaaSAuthPolicy','folsom-granite-access',{'modelRefs':[{'name':'folsom-granite','namespace':NS}],'subjects':{'groups':[],'users':[USER]},'meteringMetadata':{'organizationId':'folsom-testbed','costCenter':'qualification'}})
    subscription=obj('MaaSSubscription','folsom-qualification',{'owner':{'groups':[],'users':[USER]},'modelRefs':[{'name':'folsom-granite','namespace':NS,'tokenRateLimits':[{'limit':128,'window':'1m'}]}],'priority':10})
    auth['metadata']['namespace']='models-as-a-service'
    subscription['metadata']['namespace']='models-as-a-service'
    ingress=obj('NetworkPolicy','granite-maas-ingress',{'podSelector':{'matchLabels':{'role':'granite-provider'}},'policyTypes':['Ingress'],'ingress':[{'from':[{'namespaceSelector':{'matchLabels':{'kubernetes.io/metadata.name':'openshift-ingress'}},'podSelector':{'matchLabels':{'gateway.networking.k8s.io/gateway-name':'maas-default-gateway'}}}],'ports':[{'protocol':'TCP','port':8080}]}]},api='networking.k8s.io/v1')
    return {'apiVersion':'v1','kind':'List','items':[sa,model,ref,auth,subscription,ingress]}

if __name__=='__main__':
    Path(__file__).with_name('deploy').joinpath('maas-access.json').write_text(json.dumps(build(),indent=2)+'\n')
