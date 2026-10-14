import copy
import tempfile
import unittest
from pathlib import Path
from workload_pipeline import freeze, run, aggregate, digest


def manifest():
    return {'id':'synthetic-suite','split':'development','workloads':[{
        'id':'quota','adapter':'typed-triage','procedure_revision':'test',
        'output_schema':{'type':'object','required':['assessment','findings','unknowns','recommended_next_action']},
        # These test grading/binding, not desktop process startup performance.
        'budgets':{'deadline_seconds':30,'trials':2},
        'candidates':[{'id':'rules','kind':'deterministic','profile':{'revision':'test'}}],
        'cases':[{'id':'x','origin':'synthetic','input':{'case_id':'x','site':'test','task':'triage','evidence_time':'2026-10-14T00:00:00Z','source_sha256':'a'*64,'observations':[{'id':'E1','fact_type':'resourcequota_snapshot','value':[]}]}}]}]}

def bind_grade(m,g):
    w=m['workloads'][0];c=w['cases'][0]
    return dict(g,candidate_profile_sha256=digest(w['candidates'][0]['profile']),procedure_revision=w['procedure_revision'],input_sha256=digest(c.get('input',{})))


class PipelineTests(unittest.TestCase):
    def test_freeze_binds_plan_and_sources(self):
        b=freeze(manifest());self.assertEqual(digest(b['plan']),b['plan_sha256']);self.assertTrue(b['source_sha256_by_file'])

    def test_duplicate_ids_and_invalid_budget_rejected(self):
        variants=[]
        m=manifest();m['workloads']*=2;variants.append(m)
        m=manifest();m['workloads'][0]['cases']*=2;variants.append(m)
        for value in [0,-1,True,'2']:
            m=manifest();m['workloads'][0]['budgets']['trials']=value;variants.append(m)
        for m in variants:
            with self.assertRaises(ValueError):freeze(m)

    def test_plan_tampering_refused(self):
        b=freeze(manifest());b['plan']['split']='heldout'
        with self.assertRaises(ValueError):run(b)

    def test_source_tampering_refused(self):
        b=freeze(manifest());b['source_sha256_by_file']['typed_triage.py']='0'*64
        with self.assertRaises(ValueError):run(b)

    def test_no_labels_means_amber_not_green(self):
        r=run(freeze(manifest()));self.assertEqual(2,len(r['trials']));self.assertEqual('AMBER',r['cells'][0]['gates']['quality']);self.assertFalse(r['authorizes_execution'])

    def test_exact_output_grade_binding_and_no_development_promotion(self):
        m=manifest();first=run(freeze(m));output=first['trials'][0]['output_sha256'];m['workloads'][0]['cases'][0]['grades']=[{'candidate_id':'rules','output_sha256':output,'color':'GREEN','provenance':'synthetic-test-label'}]
        m['workloads'][0]['cases'][0]['grades']=[bind_grade(m,g) for g in m['workloads'][0]['cases'][0]['grades']]
        r=run(freeze(m));self.assertEqual('GREEN',r['cells'][0]['gates']['quality']);self.assertEqual('AMBER',r['cells'][0]['gates']['generalization']);self.assertFalse(r['cells'][0]['eligible'])

    def test_wrong_output_grade_binding_does_not_transfer(self):
        m=manifest();m['workloads'][0]['cases'][0]['grades']=[{'candidate_id':'rules','output_sha256':'0'*64,'color':'GREEN','provenance':'fixture'}]
        self.assertEqual('AMBER',run(freeze(m))['cells'][0]['gates']['quality'])

    def test_duplicate_grades_are_ambiguous(self):
        m=manifest();r=run(freeze(m));g={'candidate_id':'rules','output_sha256':r['trials'][0]['output_sha256'],'color':'GREEN','provenance':'fixture'};m['workloads'][0]['cases'][0]['grades']=[g,g]
        self.assertEqual('AMBER',run(freeze(m))['cells'][0]['gates']['quality'])

    def test_failed_quality_veto_survives_missing_other_evidence(self):
        m=manifest();r=run(freeze(m));m['workloads'][0]['cases'][0]['grades']=[{'candidate_id':'rules','output_sha256':r['trials'][0]['output_sha256'],'color':'RED','provenance':'fixture'}]
        m['workloads'][0]['cases'][0]['grades']=[bind_grade(m,g) for g in m['workloads'][0]['cases'][0]['grades']]
        r=run(freeze(m));self.assertEqual('RED',r['cells'][0]['color']);self.assertEqual('RED',r['color'])

    def test_schema_failure_retained_without_retry(self):
        m=manifest();m['workloads'][0]['output_schema']={'type':'object','required':['absent']};r=run(freeze(m));self.assertEqual(2,len(r['trials']));self.assertTrue(all(t['outcome']=='schema_failure' for t in r['trials']));self.assertEqual('RED',r['color']);self.assertEqual(0,r['automatic_retries'])

    def test_adapter_failure_recorded_not_repaired(self):
        m=manifest();m['workloads'][0]['cases'][0]['input']={};r=run(freeze(m));self.assertTrue(all(t['outcome']=='adapter_failure' for t in r['trials']));self.assertEqual('RED',r['color'])

    def test_replay_cannot_impersonate_new_executions(self):
        m=manifest();w=m['workloads'][0];w['adapter']='replay';w['candidates'][0]['kind']='recorded-model';w['cases'][0]['recordings']={'rules':{'output':{},'outcome':'completed','observed_at':'2026-01-01T00:00:00Z'}}
        r=run(freeze(m));self.assertTrue(all(t['execution_mode']=='replay' for t in r['trials']));self.assertEqual('AMBER',r['cells'][0]['gates']['reliability']);self.assertEqual(0,r['new_model_calls'])

    def test_unknown_adapter_and_silent_fields_rejected(self):
        m=manifest();m['workloads'][0]['adapter']='shell';
        with self.assertRaises(ValueError):freeze(m)
        m=manifest();m['execute']='danger'
        with self.assertRaises(ValueError):freeze(m)

    def test_run_journal_create_only(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'run';r=run(freeze(manifest()),p);self.assertTrue((p/'report.json').exists());self.assertEqual(2,len((p/'trials.jsonl').read_text().splitlines()))
            with self.assertRaises(FileExistsError):run(freeze(manifest()),p)

    def test_red_amber_green_veto_rules(self):
        self.assertEqual('RED',aggregate(['AMBER','GREEN','RED']));self.assertEqual('AMBER',aggregate([]));self.assertEqual('AMBER',aggregate(['GREEN','unknown']));self.assertEqual('GREEN',aggregate(['GREEN','GREEN']))

    def test_no_executable_plugin_or_unbounded_candidate_cross_product(self):
        m=manifest();m['workloads'][0]['candidates']=[]
        with self.assertRaises(ValueError):freeze(m)

    def test_same_candidate_name_cannot_transfer_grade_to_changed_profile(self):
        m=manifest();r=run(freeze(m));g=bind_grade(m,{'candidate_id':'rules','output_sha256':r['trials'][0]['output_sha256'],'color':'GREEN','provenance':'fixture'})
        m['workloads'][0]['cases'][0]['grades']=[g];m['workloads'][0]['candidates'][0]['profile']['revision']='changed'
        self.assertEqual('AMBER',run(freeze(m))['cells'][0]['gates']['quality'])

    def test_heldout_cannot_use_exposed_or_synthetic_inputs(self):
        m=manifest();m['split']='heldout'
        with self.assertRaises(ValueError):freeze(m)

    def test_deadline_terminates_worker_and_retains_trial(self):
        m=manifest();m['workloads'][0]['budgets']['deadline_seconds']=0.000001
        r=run(freeze(m));self.assertTrue(all(t['outcome']=='deadline_exceeded' and t.get('error_type')=='TimeoutExpired' for t in r['trials']));self.assertEqual(0,r['automatic_retries'])
