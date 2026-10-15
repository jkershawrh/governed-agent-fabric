import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import clause_decision as c
import clause_requirements as req
import public_benchmark as benchmark
import workload_pipeline as pipeline
import proxy_inference
from industry_emulator import candidate_case
from scripts import run_clause_requirements_v2 as runner


class ClauseRequirementsTests(unittest.TestCase):
    def setUp(self):
        self.cases=req.load_authored()
        self.profile={'id':'test','api_base':'https://example.test/v1','model':'test','system_fingerprint':'fp','max_tokens':64,'timeout_seconds':30}

    def test_authored_references_are_separate_and_all_outcomes_count(self):
        self.assertEqual(8,len(self.cases))
        self.assertEqual(8,len({c['id'] for c in self.cases}))
        for case in self.cases:
            self.assertEqual('GREEN',req.verify(case,case['reference']))
            self.assertFalse(c.valid_reference(case))
            for decision in c.DECISIONS:
                self.assertEqual('GREEN' if {'decision':decision}==case['reference'] else 'RED',req.verify(case,{'decision':decision}))
        self.assertEqual('RED',req.verify(self.cases[0],{'relevant':True}))

    def test_changed_or_missing_diagnostic_evidence_never_passes(self):
        for key,value in [('id','unknown'),('reference',{'decision':'relevant'}),('input',{'category':'Governing Law','excerpt':'altered'})]:
            changed=copy.deepcopy(self.cases[0]);changed[key]=value
            changed['reference_sha256']=benchmark.digest(changed['reference'])
            self.assertEqual('AMBER',req.verify(changed,changed['reference']))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cases.json'
            with self.assertRaises(ValueError):req.load_authored(p)
            p.write_text('{}')
            with self.assertRaises(ValueError):req.load_authored(p)

    def test_old_prompts_are_unchanged_and_new_prompt_has_no_reference_fields(self):
        pins=json.loads(Path('evidence/clause-requirements-v2/v1-prompt-digests.json').read_text())
        for case in self.cases:
            messages=req.build_messages(case['input'])
            self.assertEqual(pins[case['id']],benchmark.digest(c.build_messages(case['input'])))
            last=json.loads(messages[-1]['content'])
            self.assertEqual({'category','definition','excerpt'},set(last))
            self.assertEqual(case['input']['excerpt'],last['excerpt'])
            self.assertNotIn(case['id'],json.dumps(messages))
            self.assertNotIn('reference_provenance',json.dumps(messages))
        with self.assertRaises(ValueError):req.build_messages(dict(self.cases[0]['input'],reference=self.cases[0]['reference']))

    def test_pipeline_versions_authored_scope_and_proxy_enablement(self):
        for procedure in (c.PROCEDURE,req.PROCEDURE):
            plan=req.plan_for(self.cases[0],self.profile,procedure=procedure)
            bundle=pipeline.freeze(plan)
            with patch.dict('os.environ',{},clear=True):
                with self.assertRaises(ValueError):pipeline.run(bundle)
            plan['workloads']=plan['workloads'][:1]
            result=pipeline.run(pipeline.freeze(plan))
            self.assertEqual('completed',result['trials'][0]['outcome'])
            self.assertEqual(req.verify(self.cases[0],c.baseline(self.cases[0]['input'])),result['trials'][0]['quality'])
            self.assertFalse(result['cells'][0]['eligible'])
        for key,value in [('procedure_revision',c.PROCEDURE),('verifier','unknown'),('output_schema',benchmark.SCHEMA)]:
            changed=req.plan_for(self.cases[0],self.profile)
            changed['workloads'][1][key]=value
            with self.assertRaises(ValueError):pipeline.freeze(changed)

    def test_new_proxy_procedure_uses_exact_schema_and_actor_visible_prompt(self):
        response={'model':'test','system_fingerprint':'fp','choices':[{'index':0,'finish_reason':'stop','message':{'content':'{"decision":"needs_review"}'}}],'usage':{}}
        with patch.object(proxy_inference,'request',side_effect=[{'data':[{'id':'test'}]},response]) as api:
            result=pipeline.invoke(req.ADAPTER,candidate_case(self.cases[0]),{'profile':self.profile})
        body=api.call_args_list[1].args[2]
        self.assertEqual(c.SCHEMA,body['response_format']['json_schema']['schema'])
        self.assertEqual(req.build_messages(self.cases[0]['input']),body['messages'])
        self.assertEqual({'decision':'needs_review'},result['answer'])

    def test_phase_plans_keep_paired_diagnostics_separate_from_confirmation(self):
        probes=runner.bundles_for('probe',self.profile)
        qualification=runner.bundles_for('qualification',self.profile)
        self.assertEqual(18,len(probes));self.assertEqual(40,len(qualification))
        self.assertEqual([c.PROCEDURE,req.PROCEDURE]*9,[b['plan']['workloads'][1]['procedure_revision'] for b in probes])
        confirmation={x['id'] for x in c.load_references()['cohorts']['confirmation40']}
        self.assertFalse(confirmation & {b['plan']['workloads'][0]['cases'][0]['id'] for b in probes+qualification})
        runner.validate_bundles(probes);runner.validate_bundles(qualification)
        changed=copy.deepcopy(probes);changed[0]['source_sha256_by_file']['clause_requirements.py']='0'*64
        with self.assertRaises(ValueError):runner.validate_bundles(changed)
        with self.assertRaises(ValueError):runner.validate_bundles(probes[:-1])

    def test_diagnostic_gate_requires_all_nine_revised_trials_without_excluding_control(self):
        bundles=runner.bundles_for('probe',self.profile)
        rows=[]
        for bundle in bundles:
            for w in bundle['plan']['workloads']:
                case=w['cases'][0];answer=case['reference']
                binding=runner.binding(w)
                rows.append({'case_id':case['id'],'workload_id':w['id'],'candidate_id':w['candidates'][0]['id'],
                    'trial':1,'outcome':'completed','output':answer,'output_sha256':pipeline.digest(answer),
                    'binding_sha256':pipeline.digest(binding),'usage':{'total_tokens':200},'local_elapsed_seconds':1,
                    'automatic_retries':0})
        report={'trials':rows,'stop_reason':None,'visited_cases':18,'unrun_decisions':0}
        self.assertTrue(runner.diagnostics_passed(report,bundles))
        revised=[i for i,row in enumerate(rows) if row['candidate_id'].endswith('-v2')]
        self.assertEqual(9,len(revised))
        for mutation in ('wrong','missing','duplicate','late','usage','binding'):
            altered=copy.deepcopy(report)
            if mutation=='missing':altered['trials'].pop(revised[-1])
            elif mutation=='duplicate':altered['trials'][revised[-1]]=copy.deepcopy(altered['trials'][revised[0]])
            elif mutation=='wrong':altered['trials'][revised[0]]['output']={'decision':'relevant'}
            elif mutation=='late':altered['trials'][revised[0]]['local_elapsed_seconds']=41
            elif mutation=='usage':altered['trials'][revised[0]]['usage']['total_tokens']=None
            else:altered['trials'][revised[0]]['binding_sha256']='0'*64
            self.assertFalse(runner.diagnostics_passed(altered,bundles),mutation)
        altered=copy.deepcopy(report);altered['stop_reason']='mechanical-failure'
        self.assertFalse(runner.diagnostics_passed(altered,bundles))

    def test_known_real_failure_is_reproduced_in_both_diagnostic_arms(self):
        bundles=runner.bundles_for('probe',self.profile)
        for bundle in bundles[-2:]:
            w=bundle['plan']['workloads'][1]
            self.assertEqual('CUAD-1be1b6967cd0e20c',w['cases'][0]['id'])
            self.assertEqual(c.VERIFIER,w['verifier'])
            self.assertEqual({'decision':'needs_review'},w['cases'][0]['reference'])
        self.assertTrue(all(b['plan']['workloads'][1]['verifier']==req.VERIFIER for b in bundles[:-2]))
