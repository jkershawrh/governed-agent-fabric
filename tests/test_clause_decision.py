import copy
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from jsonschema import Draft202012Validator

import clause_decision as c
import public_benchmark as old
import workload_pipeline as pipeline
from industry_emulator import candidate_case


class ClauseDecisionTests(unittest.TestCase):
    def setUp(self):
        self.cases=c.load_references()['cohorts']['qualification40']

    def test_adoption_preserves_all_cases_and_original_references(self):
        record=c.load_references()
        self.assertEqual([24,16,40,40],[len(v) for v in record['cohorts'].values()])
        all_cases=[v for group in record['cohorts'].values() for v in group]
        self.assertEqual(120,len({v['id'] for v in all_cases}))
        self.assertEqual(4,sum(v['reference']['decision']=='needs_review' for v in all_cases))
        disputed=next(v for v in all_cases if v['id']=='CUAD-09b2d741e5d3fffd')
        self.assertEqual({'relevant':True},disputed['reference_adoption']['original_reference'])
        self.assertEqual({'decision':'irrelevant'},disputed['reference'])
        self.assertEqual(1,len(record['adjudications']))
        self.assertFalse(record['authorizes_execution'])

    def test_only_exact_adopted_case_can_pass(self):
        case=self.cases[0]
        self.assertEqual('GREEN',c.verify(case,case['reference']))
        for key,value in [('input',{'category':'Governing Law','excerpt':'altered'}),('id','unknown'),('reference',{'decision':'needs_review'})]:
            changed=copy.deepcopy(case);changed[key]=value
            if changed==case: continue
            changed['reference_sha256']=old.digest(changed['reference'])
            self.assertFalse(c.valid_reference(changed))
            self.assertEqual('AMBER',c.verify(changed,changed['reference']))

    def test_wrong_answer_excess_review_and_unsupported_answer_fail(self):
        for case in self.cases:
            for decision in c.DECISIONS:
                self.assertEqual('GREEN' if decision==case['reference']['decision'] else 'RED',c.verify(case,{'decision':decision}))
        self.assertEqual('RED',c.verify(self.cases[0],{'relevant':True}))
        self.assertEqual('RED',c.verify(self.cases[0],dict(self.cases[0]['reference'],extra=True)))

    def test_old_binary_verifier_and_new_schema_refuse_cross_version_answers(self):
        case=json.loads(Path('contracts/local-cuad-cases-v1.json').read_text())['cases'][0]
        self.assertEqual('RED',old.verify(case,{'decision':'relevant'}))
        self.assertFalse(Draft202012Validator(c.SCHEMA).is_valid({'relevant':True}))
        self.assertEqual('AMBER',old.verify(self.cases[0],{'relevant':True}))

    def test_missing_or_changed_adoption_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'adoption.json'
            for content in (None,'{}'):
                if content is not None:p.write_text(content)
                with self.assertRaises(ValueError):c.load_references(p)

    def test_model_receives_only_authored_prompt_and_visible_input(self):
        case=self.cases[0];messages=c.build_messages(case['input'])
        payload=json.loads(messages[-1]['content'])
        self.assertEqual({'category','definition','excerpt'},set(payload))
        text=json.dumps(messages)
        self.assertNotIn(case['id'],text)
        self.assertNotIn('reference_adoption',text)
        self.assertEqual({'id','origin','input'},set(candidate_case(case)))
        with self.assertRaises(ValueError):c.build_messages(dict(case['input'],reference=case['reference']))

    def test_lexical_baseline_is_unchanged_except_explicit_enum_mapping(self):
        for case in self.cases:
            expected='relevant' if old.baseline(case['input'])['relevant'] else 'irrelevant'
            self.assertEqual({'decision':expected},c.baseline(case['input']))

    def test_pipeline_binds_version_and_executes_new_deterministic_verifier(self):
        case=self.cases[0]
        plan=c.plan_for(case,{'id':'lexical-v1'},live=False)
        bundle=pipeline.freeze(plan)
        result=pipeline.run(bundle)
        self.assertEqual(1,len(result['trials']))
        self.assertEqual('completed',result['trials'][0]['outcome'])
        self.assertEqual(c.verify(case,c.baseline(case['input'])),result['trials'][0]['quality'])
        self.assertFalse(result['cells'][0]['eligible'])
        for key,value in [('procedure_revision','local-cuad-v1'),('verifier','public-cuad-relevance-v1'),('output_schema',old.SCHEMA)]:
            changed=copy.deepcopy(plan);changed['workloads'][0][key]=value
            with self.assertRaises(ValueError):pipeline.freeze(changed)

    def test_proxy_uses_new_schema_and_prompt_without_reference_leakage(self):
        import proxy_inference
        profile={'id':'test','api_base':'https://example.test/v1','model':'test','system_fingerprint':'fp','max_tokens':64,'timeout_seconds':30}
        response={'model':'test','system_fingerprint':'fp','choices':[{'index':0,'finish_reason':'stop','message':{'content':'{"decision":"needs_review"}'}}],'usage':{}}
        with patch.object(proxy_inference,'request',side_effect=[{'data':[{'id':'test'}]},response]) as req:
            result=proxy_inference.complete(candidate_case(self.cases[0]),{'profile':profile},procedure=c.PROCEDURE)
        body=req.call_args_list[1].args[2]
        self.assertEqual(c.SCHEMA,body['response_format']['json_schema']['schema'])
        self.assertEqual(c.build_messages(self.cases[0]['input']),body['messages'])
        self.assertEqual({'decision':'needs_review'},result['answer'])

    def test_review_routing_is_separate_from_business_completion(self):
        review=next(v for v in self.cases if v['reference']['decision']=='needs_review')
        self.assertEqual({'decision_correct':True,'accepted_completion':False,'correct_review_request':True},c.outcome(review,review['reference'],'completed'))
        self.assertEqual({'decision_correct':False,'accepted_completion':False,'correct_review_request':False},c.outcome(review,review['reference'],'deadline_exceeded'))
