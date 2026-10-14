"""Separate governed development access to Oberon's existing Red Hat-hosted 8B service."""
import json

def build_manifest():
    alias='folsom-llama8b';namespace='folsom-agent-testbed';actor='system:serviceaccount:folsom-agent-testbed:maas-access-client'
    def resource(kind,name,ns,spec,annotations=None):
        metadata={'name':name,'namespace':ns,'labels':{'folsom-agent-testbed':'eight-b-development'}}
        if annotations:metadata['annotations']=annotations
        return {'apiVersion':'maas.opendatahub.io/v1alpha1','kind':kind,'metadata':metadata,'spec':spec}
    model=resource('ExternalModel',alias,namespace,{'provider':'openai','targetModel':'llama31-8b-w8a8','endpoint':'llama31-8b-w8a8-predictor.rhoai-learning.svc.cluster.local','credentialRef':{'name':'model-upstream-credential'}},{'maas.opendatahub.io/port':'80','maas.opendatahub.io/tls':'false'})
    ref=resource('MaaSModelRef',alias,namespace,{'modelRef':{'kind':'ExternalModel','name':alias}})
    auth=resource('MaaSAuthPolicy',alias+'-access','models-as-a-service',{'modelRefs':[{'name':alias,'namespace':namespace}],'subjects':{'groups':[],'users':[actor]},'meteringMetadata':{'organizationId':'folsom-testbed','costCenter':'eight-b-development'}})
    sub=resource('MaaSSubscription','folsom-8b-pilot','models-as-a-service',{'owner':{'groups':[],'users':[actor]},'modelRefs':[{'name':alias,'namespace':namespace,'tokenRateLimits':[{'limit':2048,'window':'1m'}]}],'priority':10})
    return {'apiVersion':'v1','kind':'List','items':[model,ref,auth,sub]}

if __name__=='__main__':print(json.dumps(build_manifest(),indent=2))
