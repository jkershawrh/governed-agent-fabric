import unittest
from copy import deepcopy
from model_neutral import comparable, bind_result, build_candidate_request

class ModelNeutralTests(unittest.TestCase):
    def setUp(self):
        self.arm={'workload_revision':'w1','procedure_revision':'p1','arm':'normalized','corpus_sha256':'a'*64,'rubric_sha256':'b'*64,'case_ids':['C06','C08'],'budgets':{'output_tokens':640,'context_tokens':2048,'deadline_seconds':120,'concurrency':1},'candidate_profile_sha256':'c'*64}
    def test_model_contrast_changes_profile_only(self):
        other=deepcopy(self.arm);other['candidate_profile_sha256']='d'*64
        self.assertTrue(comparable(self.arm,other,'candidate')['comparable'])
    def test_budget_change_is_not_clean_model_contrast(self):
        other=deepcopy(self.arm);other['budgets']['output_tokens']=384
        self.assertFalse(comparable(self.arm,other,'candidate')['comparable'])
    def test_rubric_or_corpus_change_invalidates_comparison(self):
        for key in ['rubric_sha256','corpus_sha256','workload_revision','case_ids']:
            other=deepcopy(self.arm);other[key]='different';self.assertFalse(comparable(self.arm,other,'candidate')['comparable'])
    def test_prompt_change_and_model_change_is_confounded(self):
        other=deepcopy(self.arm);other.update(procedure_revision='p2',candidate_profile_sha256='d'*64,arm='raw')
        self.assertFalse(comparable(self.arm,other,'candidate')['comparable'])
    def test_engineering_contrast_holds_candidate_and_budget(self):
        other=deepcopy(self.arm);other.update(procedure_revision='p2',arm='raw')
        self.assertTrue(comparable(self.arm,other,'engineering')['comparable'])
        other['candidate_profile_sha256']='d'*64;self.assertFalse(comparable(self.arm,other,'engineering')['comparable'])
    def test_missing_binding_cannot_pass(self):
        other=deepcopy(self.arm);del other['rubric_sha256'];self.assertFalse(comparable(self.arm,other,'candidate')['comparable'])
    def test_unknown_contrast_rejected(self):
        with self.assertRaises(ValueError):comparable(self.arm,self.arm,'whatever')
    def test_result_cannot_migrate_to_another_profile(self):
        result={'binding':deepcopy(self.arm),'quality':'GREEN'};other=deepcopy(self.arm);other['candidate_profile_sha256']='d'*64
        with self.assertRaises(ValueError):bind_result(other,result)
    def test_exact_result_binding_never_grants_permission(self):
        r=bind_result(self.arm,{'binding':deepcopy(self.arm),'quality':'RED'})
        self.assertEqual('RED',r['quality']);self.assertFalse(r['authorizes_execution'])
    def test_same_model_alias_does_not_override_revision_binding(self):
        result={'binding':deepcopy(self.arm),'model_alias':'same','quality':'GREEN'};other=deepcopy(self.arm);other['procedure_revision']='p2'
        with self.assertRaises(ValueError):bind_result(other,result)
    def test_adapters_change_only_model_name_for_same_arm(self):
        case={'case_id':'test','site':'test','evidence_time':'now','task':'triage','observations':[{'id':'E1','fact_type':'x','value':1}],'source_sha256':'a'*64}
        for arm in ['raw','normalized']:
            a=build_candidate_request(case,{'served_model':'model-a'},arm,640);b=build_candidate_request(case,{'served_model':'model-b'},arm,640)
            a.pop('model');b.pop('model');self.assertEqual(a,b);self.assertEqual(640,a['max_tokens']);self.assertNotIn('tools',a)
    def test_result_with_unknown_quality_is_not_green(self):
        with self.assertRaises(ValueError):bind_result(self.arm,{'binding':deepcopy(self.arm),'quality':'maybe'})

    def test_gateway_alias_and_runtime_model_are_separate(self):
        case={'case_id':'test','site':'test','evidence_time':'now','task':'triage','observations':[],'source_sha256':'a'*64}
        profile={'served_model':'runtime-name','request_model':'gateway-alias'}
        self.assertEqual('gateway-alias',build_candidate_request(case,profile,'normalized',640)['model'])
