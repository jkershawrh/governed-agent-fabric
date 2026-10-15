import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from jsonschema import Draft202012Validator
import clause_decision as clause
import clause_requirements as requirements
import clause_evidence as evidence
import proxy_inference
import workload_pipeline as pipeline
from industry_emulator import candidate_case


class ClauseEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.notice='Notice Period To Terminate Renewal'
        self.profile={'id':'test-evidence','api_base':'https://example.test/v1','model':'test',
                      'system_fingerprint':'fp','max_tokens':128,'timeout_seconds':30}

    def check(self,text,fact,decision='relevant',quote=None,category=None):
        data={'category':category or self.notice,'excerpt':text}
        raw={'decision':decision,'evidence':text if quote is None else quote,'fact':fact}
        return evidence.check(data,raw)

    def test_valid_notice_evidence_is_bound_to_exact_source_offsets(self):
        quote='Notice of non-renewal must be given at least thirty (30) calendar days before expiry.'
        text='Invoices are due in 7 days. '+quote
        result=self.check(text,'thirty (30) calendar days',quote=quote)
        self.assertEqual({'decision':'relevant'},result['answer'])
        self.assertEqual('supported',result['evidence_check']['status'])
        for key in ('evidence_span','fact_span'):
            span=result['evidence_check'][key]
            self.assertEqual(span['text'],text[span['start']:span['end']])
        self.assertEqual(pipeline.digest({'category':self.notice,'excerpt':text}),result['evidence_check']['input_sha256'])
        self.assertEqual(pipeline.digest(result['model_evidence']),result['model_evidence_sha256'])

    def test_missing_or_invented_unit_routes_to_review_and_retains_raw_answer(self):
        text='Notice of non-renewal must be given at least 120 prior to expiry.'
        for fact in (None,'120','120 days','prior'):
            result=self.check(text,fact)
            self.assertEqual({'decision':'needs_review'},result['answer'])
            self.assertEqual({'decision':'relevant'},result['raw_model_answer'])
            self.assertTrue(result['evidence_check']['intervened'])
            self.assertNotEqual('supported',result['evidence_check']['status'])

    def test_unrelated_and_same_sentence_periods_do_not_supply_notice_duration(self):
        missing='Notice of non-renewal must be given at least 120 prior to expiry.'
        for text,fact in [(missing+' Invoices are due within 7 days.','7 days'),
                          ('A 21 day cure period applies; '+missing,'21 day'),
                          ('The agreement renews for two years unless notice of non-renewal is given at least 120 prior to expiry.','two years'),
                          ('Payment is due within 7 days and notice of non-renewal must be given at least 120 prior to expiry.','7 days')]:
            self.assertEqual({'decision':'needs_review'},self.check(text,fact)['answer'])

    def test_known_real_failure_is_not_silently_repaired(self):
        case=next(c for c in clause.load_references()['cohorts']['qualification40'] if c['id']=='CUAD-1be1b6967cd0e20c')
        quote='written notice of non-renewal to the other Party no less than 120 prior to the applicable expiry date'
        result=self.check(case['input']['excerpt'],'120 days',quote=quote)
        self.assertEqual(case['reference'],result['answer'])
        self.assertEqual('fact_not_in_evidence',result['evidence_check']['status'])

    def test_fabricated_ambiguous_or_redacted_quotes_never_support_relevant(self):
        text='Notice of non-renewal requires 30 days before expiry.'
        for source,quote,fact in [(text,text.replace('30','60'),'60 days'),
                                 (text+' '+text,text,'30 days'),
                                 (text.replace('30','[REDACTED]'),'Notice of non-renewal requires [REDACTED] days before expiry.','[REDACTED] days')]:
            self.assertEqual({'decision':'needs_review'},self.check(source,fact,quote=quote)['answer'])

    def test_supported_unit_forms_and_notice_before_or_after_duration(self):
        for fact in ('30 days','three months','sixty (60) days','2 weeks','one hundred twenty days'):
            for text in (f'Notice of non-renewal must be given {fact} before expiry.',
                         f'To prevent renewal, a party must give {fact} written notice before expiry.'):
                self.assertEqual({'decision':'relevant'},self.check(text,fact)['answer'],text)
        self.assertEqual({'decision':'needs_review'},self.check('Notice of non-renewal requires potato days before expiry.','potato days')['answer'])

    def test_law_evidence_requires_governing_relationship_and_literal_fact(self):
        text='This agreement is governed by the laws of the State of Oregon.'
        result=self.check(text,'State of Oregon',category='Governing Law')
        self.assertEqual({'decision':'relevant'},result['answer'])
        for excerpt,fact in [('The supplier is incorporated in Oregon.','Oregon'),
                             (text,'Texas'),
                             ('This agreement is governed by the laws of [REDACTED].','[REDACTED]'),
                             ('This agreement is governed by applicable law.','law')]:
            self.assertEqual({'decision':'needs_review'},self.check(excerpt,fact,category='Governing Law')['answer'])

    def test_jurisdiction_from_other_clause_cannot_supply_governing_fact(self):
        text='The supplier is incorporated in Texas. This agreement is governed by the laws of Oregon.'
        self.assertEqual({'decision':'needs_review'},self.check(text,'Texas',category='Governing Law')['answer'])
        self.assertEqual({'decision':'relevant'},self.check(text,'Oregon',category='Governing Law')['answer'])
        text='This contract shall be interpreted in accordance with English law.'
        self.assertEqual({'decision':'relevant'},self.check(text,'English',category='Governing Law')['answer'])

    def test_negative_and_review_decisions_are_retained_without_fabricated_proof(self):
        for decision in ('irrelevant','needs_review'):
            raw={'decision':decision,'evidence':None,'fact':None}
            result=evidence.check({'category':self.notice,'excerpt':'Payment is due.'},raw)
            self.assertEqual({'decision':decision},result['answer'])
            self.assertFalse(result['evidence_check']['intervened'])
            self.assertEqual('not_positive_support_checked',result['evidence_check']['status'])
        self.assertFalse(evidence.check({'category':self.notice,'excerpt':'Payment is due.'},raw)['authorizes_execution'])

    def test_malformed_internal_response_is_an_error_not_correct_review(self):
        data={'category':self.notice,'excerpt':'Payment is due.'}
        for raw in ({'decision':'relevant'}, {'decision':'relevant','evidence':4,'fact':None},
                    {'decision':'irrelevant','evidence':None,'fact':None,'extra':True}):
            with self.assertRaises(ValueError):evidence.check(data,raw)
        with self.assertRaises(ValueError):evidence.build_messages(dict(data,reference={'decision':'irrelevant'}))

    def test_prompt_and_adapter_keep_reference_hidden_and_retain_evidence(self):
        case=requirements.load_authored()[0]
        raw={'decision':'relevant','evidence':case['input']['excerpt'],'fact':'72 days'}
        response={'model':'test','system_fingerprint':'fp','choices':[{'index':0,'finish_reason':'stop','message':{'content':json.dumps(raw)}}],'usage':{'prompt_tokens':200,'completion_tokens':50,'total_tokens':250}}
        with patch.object(proxy_inference,'request',side_effect=[{'data':[{'id':'test'}]},response]) as api:
            result=pipeline.invoke(evidence.ADAPTER,candidate_case(case),{'profile':self.profile})
        body=api.call_args_list[1].args[2]
        self.assertEqual(evidence.SCHEMA,body['response_format']['json_schema']['schema'])
        self.assertEqual(evidence.build_messages(case['input']),body['messages'])
        self.assertNotIn(case['id'],json.dumps(body['messages']))
        self.assertNotIn('reference',json.loads(body['messages'][-1]['content']))
        self.assertEqual({'decision':'needs_review'},result['answer'])
        self.assertEqual(raw,result['model_evidence'])
        self.assertEqual(1,result['model_calls'])

    def test_pipeline_rejects_wrong_procedure_and_preserves_all_new_source_bindings(self):
        case=requirements.load_authored()[0]
        plan=evidence.plan_for(case,self.profile)
        frozen=pipeline.freeze(plan)
        self.assertIn('clause_evidence.py',frozen['source_sha256_by_file'])
        self.assertEqual(clause.SCHEMA,plan['workloads'][1]['output_schema'])
        with patch.dict('os.environ',{},clear=True):
            with self.assertRaises(ValueError):pipeline.run(frozen)
        for key,value in [('procedure_revision',requirements.PROCEDURE),('output_schema',evidence.SCHEMA),('verifier','unreviewed')]:
            changed=copy.deepcopy(plan);changed['workloads'][1][key]=value
            with self.assertRaises(ValueError):pipeline.freeze(changed)

    def test_authored_references_and_original_prompts_remain_unchanged(self):
        pins=json.loads(Path('evidence/clause-requirements-v2/v1-prompt-digests.json').read_text())
        for case in requirements.load_authored():
            self.assertEqual(pins[case['id']],pipeline.digest(clause.build_messages(case['input'])))
            self.assertEqual(case['reference_sha256'],pipeline.digest(case['reference']))
        self.assertTrue(Draft202012Validator(evidence.SCHEMA).is_valid({'decision':'relevant','evidence':'literal','fact':None}))


if __name__=='__main__':unittest.main()
