import unittest
from unittest.mock import patch,MagicMock
from maas_live import Lease, validate_profile

PROFILE={'id':'granite-2b-cpu','subscription':'folsom-triage-pilot','request_model':'granite-2b-cpu','served_model':'granite-2b-cpu','request_path':'/folsom-agent-testbed/folsom-granite/v1/chat/completions','gateway_model_name':'folsom-granite'}
OWNER='system:serviceaccount:folsom-agent-testbed:maas-access-client'
class LeaseTests(unittest.TestCase):
    def request(self,method,path,token=None,body=None):
        if method=='POST' and path.endswith('api-keys'):return 201,{'id':'k','key':'secret'}
        if method=='DELETE':self.revoked=True;return 204,{}
        if method=='GET':return 200,{'username':self.owner,'subscription':PROFILE['subscription'],'status':'revoked' if self.revoked else 'active'}
        return 200,{'data':[],'has_more':False}
    def setUp(self):self.owner=OWNER;self.revoked=False
    def test_bound_lease_revokes_with_readback(self):
        l=Lease(PROFILE,self.request,'identity');l.acquire();self.assertEqual('secret',l.key);self.assertTrue(l.close());self.assertTrue(self.revoked)
    def test_owner_mismatch_stops_and_cleans_up(self):
        self.owner='someone-else';l=Lease(PROFILE,self.request,'identity')
        with self.assertRaises(ValueError):l.acquire()
        self.assertTrue(l.close());self.assertTrue(self.revoked)
    def test_unknown_subscription_or_path_refused(self):
        for k in ['subscription','request_path','request_model','served_model','gateway_model_name']:
            p=dict(PROFILE);p[k]='other'
            with self.assertRaises(ValueError):validate_profile(p)
    def test_failed_revoke_is_not_confirmed(self):
        l=Lease(PROFILE,self.request,'identity');l.acquire();self.assertFalse(l.close_request_result(500,200,{'status':'active'}))
    def test_rhoai_learning_endpoint_excluded(self):
        p=dict(PROFILE,id='llama-8b-w8a8-cpu',subscription='folsom-8b-pilot',request_model='folsom-llama8b',served_model='folsom-llama8b',gateway_model_name='folsom-llama8b',request_path='/folsom-agent-testbed/folsom-llama8b/v1/chat/completions')
        with self.assertRaises(ValueError):validate_profile(p)
    def test_transport_uses_declared_inference_timeout(self):
        from maas_live import request
        response=MagicMock();response.status=200;response.read.return_value=b'{}'
        with patch('maas_live.Gateway') as gateway:
            gateway.return_value.getresponse.return_value=response
            self.assertEqual((200,{}),request('POST','/test',timeout=120));gateway.assert_called_once_with(120)
