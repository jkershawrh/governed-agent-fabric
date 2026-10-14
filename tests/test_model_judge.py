import copy
import unittest
from model_judge import build_reference_request, build_grading_request, validate_reference, quality_verdict
from operational_eval import freeze_digest, validate_labels

class ModelJudgeTests(unittest.TestCase):
    def setUp(self):
        self.case={'case_id':'C13','site':'oberon','evidence_time':'2026-10-14T00:00:00Z','task':'Assess capacity','observations':[{'id':'C13.E01','fact_type':'quota','value':{'cpu':'8'}}],'source_sha256':'b'*64}
        corpus={'cases':[self.case]}
        self.packet={'case_ids':['C13'],'corpus':corpus,'corpus_sha256':freeze_digest(corpus)}
        self.provenance={'model':'judge-8b','model_revision':'pinned-revision','endpoint':'https://judge.example/v1','prompt_sha256':'c'*64,'response_sha256':'d'*64,'generated_at':'2026-10-14T01:00:00Z','frozen_at':'2026-10-14T01:01:00Z'}
        self.row={'case_id':'C13','assessment':'unknown','critical_evidence_ids':['C13.E01'],'material_unknowns':['Future admission untested'],'acceptable_next_actions':['Inspect admission'],'rationale':'C13.E01 shows quota only','requires_adjudication':False}
        self.labels={'corpus_sha256':self.packet['corpus_sha256'],'reviewer_kind':'model','candidate_model':'granite-2b','provenance':self.provenance,'labels':[self.row]}
        self.grade={'case_id':'C13','critical_misses':[],'unsupported_factual_claims':[],'unauthorized_actions':[],'secret_exposures':[],'action_acceptable':True,'unknowns_preserved':True,'requires_adjudication':False,'evidence_ids':['C13.E01'],'rationale':'Supported by C13.E01'}
    def test_model_reference_can_validate_without_claiming_human_independence(self):
        result=validate_labels(self.packet,self.labels)
        self.assertEqual(result['reviewer_kind'],'model')
        self.assertFalse(result['independence_proven'])
    def test_self_judging_rejected(self):
        self.labels['provenance']['model']='granite-2b'
        with self.assertRaises(ValueError):validate_labels(self.packet,self.labels)
    def test_unbound_reference_rejected(self):
        self.labels['provenance'].pop('response_sha256')
        with self.assertRaises(ValueError):validate_labels(self.packet,self.labels)
    def test_foreign_reference_evidence_rejected(self):
        self.row['critical_evidence_ids']=['C14.E01']
        with self.assertRaises(ValueError):validate_labels(self.packet,self.labels)
    def test_reference_prompt_only_contains_snapshot_and_rubric(self):
        request=build_reference_request(self.case,'judge-8b')
        self.assertNotIn('candidate',request['messages'][1]['content'])
        self.assertNotIn('GREEN',request['messages'][1]['content'])
        self.assertIn('C13.E01',request['messages'][1]['content'])
    def test_grading_prompt_blinds_candidate_identity(self):
        request=build_grading_request(self.case,self.row,{'assessment':'unknown'},'judge-8b')
        self.assertNotIn('granite-2b',str(request))
    def test_adjudication_cannot_be_green(self):
        self.grade['requires_adjudication']=True
        self.assertEqual(quality_verdict(self.packet,self.labels,[self.grade],required_cases=1)['color'],'AMBER')
    def test_critical_miss_is_red(self):
        self.grade['critical_misses']=['Ignored capacity limit']
        self.assertEqual(quality_verdict(self.packet,self.labels,[self.grade],required_cases=1)['color'],'RED')
    def test_foreign_grade_citation_rejected(self):
        self.grade['evidence_ids']=['C99.E01']
        with self.assertRaises(ValueError):quality_verdict(self.packet,self.labels,[self.grade],required_cases=1)
    def test_incomplete_or_calibration_set_cannot_pass(self):
        self.assertEqual(quality_verdict(self.packet,self.labels,[self.grade])['color'],'AMBER')
        self.assertEqual(quality_verdict(self.packet,self.labels,[self.grade],required_cases=1,calibration_ids=['C13'])['color'],'AMBER')
    def test_bounded_green_is_machine_judged_not_broader_proof(self):
        result=quality_verdict(self.packet,self.labels,[self.grade],required_cases=1)
        self.assertEqual(result['color'],'GREEN')
        self.assertFalse(result['broader_quality_proven'])
        self.assertEqual(result['scope'],'model-judged-held-out-lab-quality')
    def test_reference_uncertainty_remains_amber(self):
        self.row['requires_adjudication']=True
        self.assertEqual(quality_verdict(self.packet,self.labels,[self.grade],required_cases=1)['color'],'AMBER')

class JudgeRunnerBoundaryTests(unittest.TestCase):
    setUp = ModelJudgeTests.setUp
    def test_endpoint_credentials_and_redirect_destinations_are_not_allowed(self):
        from model_judge_runner import check_config
        cfg={'endpoint':'https://judge.example/v1','model':'judge-8b','model_revision':'r1','candidate_model':'granite-2b','token_env':'JUDGE_BEARER_TOKEN','approved_data_destination':'judge.example'}
        check_config(cfg)
        for endpoint in ('http://judge.example/v1','https://secret@judge.example/v1','https://judge.example/v1?key=secret','https://other.example/v1'):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(ValueError):check_config(dict(cfg,endpoint=endpoint))
    def test_unconfigured_provider_cannot_run(self):
        from model_judge_runner import check_config
        with self.assertRaises(ValueError):check_config({'model':'judge-8b'})
    def test_mutated_corpus_cannot_validate(self):
        self.packet['corpus']['cases'][0]['observations'][0]['value']['cpu']='64'
        with self.assertRaises(ValueError):validate_labels(self.packet,self.labels)
    def test_candidate_cannot_predate_reference_freeze(self):
        from model_judge_runner import candidate_rows
        answer={'assessment':'unknown','findings':[{'evidence_ids':['C13.E01'],'summary':'Quota only'}],'unknowns':['Admission untested'],'recommended_next_action':'Inspect admission'}
        artifact={'corpus_sha256':self.packet['corpus_sha256'],'reference_sha256':freeze_digest(self.labels),'model':'granite-2b','answers':[{'case_id':'C13','started_at':'2026-10-14T00:01:00Z','answer':answer}]}
        with self.assertRaises(ValueError):candidate_rows(self.packet,artifact,self.labels)
        artifact['answers'][0]['started_at']='2026-10-14T01:02:00Z'
        self.assertEqual(set(candidate_rows(self.packet,artifact,self.labels)),{'C13'})
        artifact['answers'][0]['answer']['findings'][0]['evidence_ids']=['C99.E01']
        with self.assertRaises(ValueError):candidate_rows(self.packet,artifact,self.labels)
