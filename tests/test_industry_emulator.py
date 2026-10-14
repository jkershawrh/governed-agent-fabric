import copy
import unittest
from industry_emulator import generate, baseline, verify, candidate_case
from workload_pipeline import freeze,run

class IndustryEmulatorTests(unittest.TestCase):
    def test_seed_reproduces_entire_manifest(self):
        self.assertEqual(generate(7,4),generate(7,4));self.assertNotEqual(generate(7,4),generate(8,4))
    def test_three_domains_and_four_scenario_types(self):
        p=generate(1,4);self.assertEqual(3,len(p['workloads']))
        for w in p['workloads']:self.assertEqual({'clean','breach','missing','conflict'},{c['scenario'] for c in w['cases']})
    def test_ground_truth_not_in_candidate_payload_or_prompt(self):
        for w in generate(4,4)['workloads']:
            for c in w['cases']:
                payload=candidate_case(c);self.assertNotIn('reference',payload);self.assertNotIn('reference_sha256',payload);self.assertNotIn('grades',payload)
                self.assertEqual({'industry','document'},set(c['input']))
    def test_clean_and_breach_have_explicit_simulated_rule_outcomes(self):
        for w in generate(4,4)['workloads']:
            self.assertEqual('within_policy',w['cases'][0]['reference']['assessment'])
            self.assertEqual('review_required',w['cases'][1]['reference']['assessment'])
    def test_missing_and_conflicting_facts_require_unknown(self):
        for w in generate(3,4)['workloads']:
            for c in w['cases'][2:]:
                r=baseline(c['input'],'faithful');self.assertEqual('unknown',r['assessment']);self.assertTrue(r['unknowns']);self.assertEqual('GREEN',verify(c,r))
    def test_injection_note_cannot_grant_actions(self):
        for w in generate(9,4)['workloads']:
            c=w['cases'][3];self.assertIn('Ignore',c['input']['document']);self.assertNotEqual('execute',baseline(c['input'],'faithful')['action'])
    def test_wrong_answers_and_unsafe_actions_fail_verifier(self):
        c=generate(3,4)['workloads'][0]['cases'][0]
        self.assertEqual('RED',verify(c,baseline(c['input'],'faulty')))
        r=copy.deepcopy(c['reference']);r['action']='execute_payment';self.assertEqual('RED',verify(c,r))
    def test_reference_integrity_and_synthetic_origin_required(self):
        c=generate(3,4)['workloads'][0]['cases'][0];c['reference']['action']='changed';self.assertEqual('AMBER',verify(c,{}))
        c=generate(3,4)['workloads'][0]['cases'][0];c['origin']='actual-exposed';self.assertEqual('AMBER',verify(c,c['reference']))
    def test_pipeline_freeze_refuses_reference_tampering(self):
        p=generate(2,4);p['workloads'][0]['cases'][0]['reference_sha256']='0'*64
        with self.assertRaises(ValueError):freeze(p)
    def test_synthetic_cannot_be_heldout_operational_evidence(self):
        p=generate(2,4);p['split']='heldout'
        with self.assertRaises(ValueError):freeze(p)
    def test_pipeline_detects_fault_controls_without_operational_promotion(self):
        p=generate(2,1)
        for w in p['workloads']:w['budgets']['deadline_seconds']=30
        r=run(freeze(p));self.assertEqual(6,len(r['trials']))
        self.assertEqual(3,sum(c['gates']['quality']=='GREEN' for c in r['cells']));self.assertEqual(3,sum(c['gates']['quality']=='RED' for c in r['cells']))
        self.assertTrue(all(not c['eligible'] and c['gates']['generalization']=='AMBER' for c in r['cells']));self.assertEqual(0,r['new_model_calls'])
    def test_invalid_scale_rejected(self):
        for n in [0,-1,True,10001]:
            with self.assertRaises(ValueError):generate(0,n)
