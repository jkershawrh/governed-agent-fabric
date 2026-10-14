import copy
import unittest
from datetime import datetime,timezone,timedelta
from operational_constraints import seal,classify,quantity

TIME='2026-10-14T21:00:00+00:00'
def receipt(data):return seal({'id':'E1','observed_at':TIME,'namespace':'folsom-model-eval','resource_uid':'uid1','resource_version':'9','collector_identity':'kube:admin','tls_verified':True,'data':data})
class OperationalConstraintTests(unittest.TestCase):
    def test_quota_uses_normalized_units_and_incremental_headroom(self):
        r=receipt({'kind':'ResourceQuota','hard':{'requests.cpu':'12','requests.memory':'28Gi','pods':'6'},'used':{'requests.cpu':'8','requests.memory':'24Gi','pods':'1'}})
        self.assertEqual('satisfied',classify(r,{'class':'quota','increment':{'requests.cpu':'1000m','requests.memory':'1024Mi','pods':'1'}},TIME)['state'])
        self.assertEqual('violated',classify(r,{'class':'quota','increment':{'requests.cpu':'8','requests.memory':'24Gi','pods':'1'}},TIME)['state'])
    def test_unsupported_or_negative_quantities_stay_unresolved(self):
        r=receipt({'kind':'ResourceQuota','hard':{'requests.cpu':'12'},'used':{'requests.cpu':'8'}})
        for value in ['-1','1e3',True]:self.assertEqual('unresolved',classify(r,{'class':'quota','increment':{'requests.cpu':value}},TIME)['state'])
    def test_stale_future_or_tampered_receipt_cannot_pass(self):
        r=receipt({'kind':'Deployment','available_replicas':1,'generation':1,'observed_generation':1})
        rule={'class':'readiness','minimum_available':1}
        for now in ['2026-10-14T21:06:00+00:00','2026-10-14T20:59:59+00:00']:self.assertEqual('unresolved',classify(r,rule,now)['state'])
        r['data']['available_replicas']=2;self.assertEqual('unresolved',classify(r,rule,TIME)['state'])
    def test_readiness_requires_current_observed_generation(self):
        r=receipt({'kind':'Deployment','available_replicas':1,'generation':2,'observed_generation':1});self.assertEqual('unresolved',classify(r,{'class':'readiness','minimum_available':1},TIME)['state'])
    def test_image_match_does_not_establish_weight_identity(self):
        r=receipt({'kind':'Pod','image_ids':['repo@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa']});a=classify(r,{'class':'runtime-image','expected_image':'repo@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'},TIME);self.assertEqual('satisfied',a['state']);self.assertFalse(a['authorizes_execution']);self.assertNotIn('weights_verified',a)
    def test_permission_is_exact_subject_action_and_target(self):
        d={'kind':'PermissionReview','subject':'worker','verb':'create','resource':'pods','namespace':'folsom-model-eval','allowed':False};r=receipt(d);rule={'class':'permission','subject':'worker','verb':'create','resource':'pods','namespace':'folsom-model-eval'}
        self.assertEqual('violated',classify(r,rule,TIME)['state']);rule['namespace']='elsewhere';self.assertEqual('unresolved',classify(r,rule,TIME)['state'])
    def test_ready_or_quota_evidence_cannot_prove_performance(self):
        r=receipt({'kind':'Deployment','available_replicas':1,'generation':1,'observed_generation':1});self.assertEqual('unresolved',classify(r,{'class':'performance','metric':'p95_seconds','maximum':20},TIME)['state'])
    def test_tls_unknown_or_unapproved_namespace_refused(self):
        for k,v in [('tls_verified',False),('namespace','rhoai-learning')]:
            r=receipt({'kind':'Deployment','available_replicas':1});r[k]=v;r=seal(r);self.assertEqual('unresolved',classify(r,{'class':'readiness','minimum_available':1},TIME)['state'])
    def test_observer_sanitizes_secrets_and_rejects_other_kinds(self):
        from operational_observer import sanitized
        obj={'kind':'Pod','metadata':{'uid':'u','resourceVersion':'1','name':'p','annotations':{'private':'omit'}},'spec':{'containers':[{'env':[{'name':'TOKEN','value':'do-not-store'}],'resources':{}}]},'status':{'containerStatuses':[{'imageID':'image'}]}}
        import json
        s=json.dumps(sanitized(obj));self.assertNotIn('do-not-store',s);self.assertNotIn('annotations',s)
        obj['kind']='Secret'
        with self.assertRaises(ValueError):sanitized(obj)
    def test_pipeline_adapter_has_no_authority_and_keeps_reason_separate(self):
        from workload_pipeline import invoke
        r=receipt({'kind':'Deployment','generation':1,'observed_generation':1,'available_replicas':1})
        v=invoke('operational-constraints',{'input':{'receipt':r,'rule':{'class':'readiness','minimum_available':1},'evaluation_at':TIME,'max_age_seconds':300}}, {'profile':{'implementation':'operational-constraints'}})
        self.assertEqual('satisfied',v['answer']['state']);self.assertFalse(v['answer']['authorizes_execution']);self.assertIn('constraint_reason',v)
