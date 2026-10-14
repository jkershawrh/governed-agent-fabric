import copy
import json
import unittest
from industry_live_protocol import build_plan, build_request
from industry_emulator import generate
from workload_pipeline import freeze

PROFILE={'id':'granite-2b-cpu','namespace':'folsom-agent-testbed','subscription':'folsom-triage-pilot','request_model':'granite-2b-cpu','served_model':'granite-2b-cpu','request_path':'/folsom-agent-testbed/folsom-granite/v1/chat/completions','gateway_model_name':'folsom-granite'}
class IndustryLiveProtocolTests(unittest.TestCase):
    def test_live_plan_has_six_fixed_cases_and_constructed_verifier(self):
        p=build_plan(PROFILE,29);self.assertEqual(3,len(p['workloads']));self.assertEqual(6,sum(len(w['cases']) for w in p['workloads']))
        for w in p['workloads']:
            self.assertEqual('maas-live',w['adapter']);self.assertEqual('constructed-industry-ground-truth-v1',w['verifier']);self.assertEqual({'clean','conflict'},{c['scenario'] for c in w['cases']})
            self.assertEqual(1,w['budgets']['trials'])
        freeze(p)
    def test_request_does_not_copy_reference_or_grade_metadata(self):
        c=generate(29,4)['workloads'][0]['cases'][0];r=build_request(c,PROFILE)
        c['reference']={'marker':'DO_NOT_SEND_GOLD'};c['grades']='DO_NOT_SEND_GRADES'
        self.assertEqual(r,build_request(c,PROFILE));self.assertNotIn('DO_NOT_SEND',json.dumps(r));self.assertNotIn('reference_sha256',json.dumps(r));self.assertEqual(512,r['max_tokens']);self.assertNotIn('tools',r)
    def test_other_namespace_and_excluded_candidate_refused(self):
        p=copy.deepcopy(PROFILE);p['namespace']='rhoai-learning'
        with self.assertRaises(ValueError):build_plan(p,29)
        p=copy.deepcopy(PROFILE);p['id']='llama-8b-w8a8-cpu'
        with self.assertRaises(ValueError):build_plan(p,29)
    def test_seed_reproducible_and_synthetic_only(self):
        self.assertEqual(build_plan(PROFILE,29),build_plan(PROFILE,29));self.assertTrue(all(c['origin']=='synthetic' for w in build_plan(PROFILE,29)['workloads'] for c in w['cases']))

    def test_isolated_eightb_preserves_cases_prompts_and_budgets(self):
        p=dict(PROFILE,id='granite-8b-w8a8-cpu',namespace='folsom-model-eval',subscription='folsom-granite8b-pilot',request_model='granite-8b-w8a8-cpu',served_model='granite-8b-w8a8-cpu',gateway_model_name='folsom-granite8b',request_path='/folsom-agent-testbed/folsom-granite8b/v1/chat/completions')
        a=build_plan(PROFILE,29);b=build_plan(p,29)
        for x,y in zip(a['workloads'],b['workloads']):
            self.assertEqual(x['budgets'],y['budgets'])
            for c,d in zip(x['cases'],y['cases']):
                self.assertEqual(c['input'],d['input']);self.assertEqual(c['reference'],d['reference'])
                self.assertEqual(c['request']['messages'],d['request']['messages'])
                self.assertEqual(c['request']['max_tokens'],d['request']['max_tokens'])
        p['namespace']='folsom-agent-testbed'
        with self.assertRaises(ValueError):build_plan(p,29)
