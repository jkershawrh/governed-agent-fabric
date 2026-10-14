"""Oberon pilot transport. Parent owns short-lived keys, outside worker timeout.
TLS verifies gateway identity. Credentials never enter frozen manifests or logs.
This is an explicitly enabled, two-profile development adapter, not placement.
"""
import http.client
import json
import os
from pathlib import Path
import socket
import ssl
import uuid

OWNER='system:serviceaccount:folsom-agent-testbed:maas-access-client'
ALLOWED={'granite-2b-cpu':('folsom-triage-pilot','granite-2b-cpu','folsom-granite'),
         'granite-8b-w8a8-cpu':('folsom-granite8b-pilot','granite-8b-w8a8-cpu','folsom-granite8b')}
NAMESPACES={'granite-2b-cpu':'folsom-agent-testbed','granite-8b-w8a8-cpu':'folsom-model-eval'}

def validate_profile(p):
    expected=NAMESPACES.get(p.get('id'))
    if p.get('namespace',expected if p.get('id')=='granite-2b-cpu' else None)!=expected:raise ValueError('unapproved provider namespace')
    sub,model,ref=ALLOWED.get(p.get('id'),(None,None,None))
    if not sub or any(p.get(k)!=v for k,v in {'subscription':sub,'request_model':model,'served_model':model,'gateway_model_name':ref,'request_path':'/folsom-agent-testbed/'+ref+'/v1/chat/completions'}.items()):raise ValueError('unapproved pilot mapping')

class Gateway(http.client.HTTPSConnection):
    def __init__(self,timeout=30):
        super().__init__('folsom-maas.apps.oberon.fm2aihpcsed.com',443,context=ssl.create_default_context(cafile=os.environ['FOLSOM_GATEWAY_CA_FILE']),timeout=timeout)
    def connect(self):
        raw=socket.create_connection((os.environ['FOLSOM_GATEWAY_CONNECT_HOST'],443),self.timeout)
        self.sock=self._context.wrap_socket(raw,server_hostname=self.host)

def request(method,path,token=None,body=None,model_name=None,timeout=30):
    connection=Gateway(timeout);headers={'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    if model_name:headers['X-Gateway-Model-Name']=model_name
    try:
        connection.request(method,path,body=json.dumps(body) if body is not None else None,headers=headers);r=connection.getresponse();raw=r.read()
        try:data=json.loads(raw)
        except ValueError:data={'non_json_response':True}
        return r.status,data
    finally:connection.close()

class Lease:
    def __init__(self,profile,transport=request,identity=None):
        validate_profile(profile);self.profile=profile;self.request=transport;self.identity=identity if identity is not None else Path(os.environ['FOLSOM_CLIENT_TOKEN_FILE']).read_text().strip();self.id=None;self.key=None;self.name='pipeline-'+uuid.uuid4().hex
    def acquire(self):
        status,key=self.request('POST','/maas-api/v1/api-keys',self.identity,{'name':self.name,'subscription':self.profile['subscription'],'expiresIn':'10m','labels':{'purpose':'workload-pipeline-development'}})
        if status!=201:raise ValueError('key creation failed')
        self.id=key['id'];self.key=key['key'];status,meta=self.request('GET','/maas-api/v1/api-keys/'+self.id,self.identity)
        if status!=200 or meta.get('username')!=OWNER or meta.get('subscription')!=self.profile['subscription']:raise ValueError('key binding mismatch')
    @staticmethod
    def close_request_result(status,read_status,meta):return status in (200,204) and read_status==200 and meta.get('status')=='revoked'
    def close(self):
        # Reconcile the exact unique name even when a create response was lost.
        if not self.id:
            status,data=self.request('POST','/maas-api/v1/api-keys/search',self.identity,{'filters':{'includeEphemeral':True,'nameContains':self.name},'pagination':{'limit':100,'offset':0}})
            if status!=200 or data.get('has_more') is not False:return False
            ids=[k['id'] for k in data.get('data',[]) if k.get('name')==self.name and k.get('username')==OWNER and k.get('subscription')==self.profile['subscription']]
        else:ids=[self.id]
        confirmed=True
        for id in ids:
            status,_=self.request('DELETE','/maas-api/v1/api-keys/'+id,self.identity);read_status,meta=self.request('GET','/maas-api/v1/api-keys/'+id,self.identity);confirmed=self.close_request_result(status,read_status,meta) and confirmed
        self.key=None;return confirmed

def complete(case,candidate):
    p=candidate['profile'];validate_profile(p);body=case['request']
    if body.get('model')!=p['request_model'] or 'tools' in body or 'tool_choice' in body:raise ValueError('request scope mismatch')
    status,data=request('POST',p['request_path'],Path(os.environ['FOLSOM_INFERENCE_KEY_FILE']).read_text().strip(),body,p['gateway_model_name'],timeout=120)
    if status!=200:raise ValueError('inference status failure')
    if data.get('model')!=p['served_model'] or data['choices'][0].get('finish_reason')!='stop':raise ValueError('model identity or truncation failure')
    return {'answer':json.loads(data['choices'][0]['message']['content']),'http_status':status,'reported_model':data['model'],'usage':data.get('usage',{}),'model_calls':1}
