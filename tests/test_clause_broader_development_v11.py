import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import clause_broader_development_v11 as stage
from test_clause_transport_observation_v1 import PROFILE, response


def good_observation(case,prior=None):
    if prior is None:prior={r['case_id']:r for r in stage.prior_replay()}
    raw=copy.deepcopy(prior[case['id']]['result']['model_evidence'])
    if case['id']=='CUAD-230e6c3cbd2f58c1':raw={'decision':'irrelevant','evidence':None,'fact':None}
    reply=response();reply['choices'][0]['message']['content']=json.dumps(raw)
    result=stage.observer.validate_response(reply,case['input'],PROFILE,'treatment',1.0)
    return {'outcome':'completed','result':result,'diagnostics':None}


def complete_rows(plan):
    base=datetime.now(timezone.utc)+timedelta(seconds=1)
    prior={r['case_id']:r for r in plan['prior_replay']}
    return [dict(case_id=c['id'],started_at=(base+timedelta(seconds=33*i)).isoformat(),
                 finished_at=(base+timedelta(seconds=33*i+1)).isoformat(),**good_observation(c,prior))
            for i,c in enumerate(plan['cases'])]


class BroaderDevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.local=self.root/'local';self.freeze=self.root/'freeze.json'
        for obj in (stage,stage.observed):
            p=patch.object(obj,'CLAIM_ROOT',self.root/'claims');p.start();self.addCleanup(p.stop)
        # This unit fixture replaces only the private destination equality check;
        # the real profile guard has its own negative test and is used by live CLI.
        p=patch.object(stage,'require_runtime_profile',side_effect=stage.candidate.validate_profile)
        p.start();self.addCleanup(p.stop);self.profile_patch=p

    def test_exact_coverage_and_unchanged_reference_digest(self):
        cases=stage.cases()
        self.assertEqual(49,len(cases));self.assertEqual(49,len({c['id'] for c in cases}))
        self.assertEqual(49,len({stage.canonical(c['input']) for c in cases}))
        self.assertEqual('ce76c83c529df31589dfe9038ce87f2ef6c11fc88a236b655aaff27e9f3a47d0',stage.candidate.pipeline.digest(cases))
        self.assertEqual(29,sum(c['input']['category']=='Notice Period To Terminate Renewal' for c in cases))

    def test_prior_replay_has_all_49_outcomes_and_retains_failure(self):
        rows=stage.prior_replay()
        self.assertEqual(49,len(rows));self.assertEqual(48,sum(r['correct'] for r in rows))
        self.assertEqual(['CUAD-230e6c3cbd2f58c1'],[r['case_id'] for r in rows if not r['correct']])

    def test_plan_has_single_treatment_slot_per_case(self):
        plan=stage.plan_for(PROFILE)
        self.assertEqual(49,len(plan['slots']))
        self.assertEqual([c['id'] for c in plan['cases']],[s['case_id'] for s in plan['slots']])
        self.assertTrue(all(s['arm']=='treatment' for s in plan['slots']))
        self.assertEqual(49,len(plan['prior_replay']))

    def test_only_complete_perfect_result_passes(self):
        plan=stage.plan_for(PROFILE);rows=complete_rows(plan);result=stage.summarize(plan,rows)
        self.assertTrue(result['stage_passed']);self.assertEqual(49,result['final_correct'])
        self.assertEqual(49,result['completed_model_calls']);self.assertEqual(49,len(result['baseline']))
        self.assertEqual(48,result['prior_replay_correct']);self.assertEqual([],result['prior_correct_regressions'])
        self.assertFalse(result['eligible']);self.assertFalse(result['authorizes_execution'])
        self.assertEqual((9,40),(result['group_statistics']['diagnostics']['planned'],result['group_statistics']['consumed_qualification']['planned']))

    def test_semantic_failure_remains_in_denominator_and_vetoes_pass(self):
        plan=stage.plan_for(PROFILE);rows=complete_rows(plan)
        i=next(i for i,c in enumerate(plan['cases']) if c['reference']['decision']=='relevant')
        reply=response();result=stage.observer.validate_response(reply,plan['cases'][i]['input'],PROFILE,'treatment',1)
        rows[i].update(result=result)
        summary=stage.summarize(plan,rows)
        self.assertFalse(summary['stage_passed']);self.assertEqual(48,summary['final_correct'])
        self.assertEqual(49,summary['completed_model_calls']);self.assertIn(rows[i]['case_id'],summary['prior_correct_regressions'])

    def test_first_mechanical_stop_preserves_49_and_diagnostics(self):
        plan=stage.plan_for(PROFILE);row=complete_rows(plan)[0]
        row.update(outcome='adapter_failure',result=None,diagnostics=stage.observer.diagnostic('completion','timeout'))
        result=stage.summarize(plan,[row])
        self.assertEqual((49,1,0,48),(result['planned_model_calls'],result['attempted_model_slots'],result['completed_model_calls'],result['unrun_model_calls']))
        self.assertEqual(row['diagnostics'],result['failure_observation']);self.assertFalse(result['stage_passed'])

    def test_changed_plan_and_success_tail_truncation_are_rejected(self):
        plan=stage.plan_for(PROFILE);rows=complete_rows(plan)
        for value in (rows[:-1],list(reversed(rows)),rows+[rows[-1]]):
            with self.assertRaises(ValueError):stage.summarize(plan,value)
        bad=copy.deepcopy(plan);bad['cases'][0]['reference']={'decision':'irrelevant'}
        with self.assertRaises(ValueError):stage.summarize(bad,rows)

    def test_runtime_equality_rejects_different_destination_or_identity(self):
        self.profile_patch.stop()
        with self.assertRaises(ValueError):stage.require_runtime_profile(PROFILE)
        with patch.object(stage,'read',return_value={'profile_sha256':stage.candidate.pipeline.digest(PROFILE)}):
            stage.require_runtime_profile(PROFILE)
            for field,value in [('api_base','https://other.example/v1'),('model','other'),('system_fingerprint','other'),('max_tokens',64)]:
                with self.subTest(field=field),self.assertRaises(ValueError):
                    stage.require_runtime_profile(dict(PROFILE,**{field:value}))

    def test_freeze_binds_broader_sources_and_plan(self):
        stage.prepare(PROFILE,self.local,self.freeze);f=json.loads(self.freeze.read_text())
        self.assertEqual(49,f['planned_model_calls']);self.assertEqual(49,f['planned_baseline_decisions'])
        self.assertIn('clause_broader_development_v11.py',f['source_sha256'])
        self.assertNotIn(PROFILE['api_base'],self.freeze.read_text())
        self.assertEqual(stage.plan_for(PROFILE),stage.load(self.local,self.freeze))

    def test_changed_source_message_profile_and_budget_refused(self):
        stage.prepare(PROFILE,self.local,self.freeze)
        with patch.object(stage,'source_hashes',return_value={}):
            with self.assertRaises(ValueError):stage.load(self.local,self.freeze)
        with patch.object(stage.candidate,'build_messages',return_value=[]):
            with self.assertRaises(ValueError):stage.load(self.local,self.freeze)
        record=json.loads(self.freeze.read_text());record['automatic_retries']=False
        self.freeze.write_text(json.dumps(record))
        with self.assertRaises(ValueError):stage.load(self.local,self.freeze)

    def test_permanent_claim_prevents_new_directory_and_refreeze(self):
        stage.prepare(PROFILE,self.local,self.freeze);stage.claim(self.local,self.freeze,'a'*40)
        self.assertTrue((stage.CLAIM_ROOT/(stage.IDENTITY+'.json')).exists())
        with self.assertRaises(FileExistsError):stage.claim(self.root/'other',self.freeze,'a'*40)
        with self.assertRaises(FileExistsError):stage.prepare(PROFILE,self.root/'again',self.root/'again.json')

    def test_failed_ci_prevents_claim_and_worker(self):
        stage.prepare(PROFILE,self.local,self.freeze)
        with patch.object(stage,'require_ready',side_effect=ValueError('CI failed')), \
             patch.object(stage.observed,'require_ready',side_effect=ValueError('CI failed')), \
             patch.object(stage.observed,'execute_one') as worker:
            with self.assertRaises(ValueError):stage.run(self.local,self.freeze,{})
            worker.assert_not_called()
        self.assertFalse((stage.CLAIM_ROOT/(stage.IDENTITY+'.json')).exists())

    def test_changed_or_failed_prerequisite_and_reference_pins_refused(self):
        pins=dict(stage.PREREQUISITES);pins[next(iter(pins))]='0'*64
        with patch.object(stage,'PREREQUISITES',pins):
            with self.assertRaises(ValueError):stage.verify_prerequisite()
        pins=dict(stage.INPUTS);pins[next(iter(pins))]='0'*64
        with patch.object(stage,'INPUTS',pins):
            with self.assertRaises(ValueError):stage.cases()
        original=stage.read;folder='evidence/clause-observed-comparison-v10/results/'
        for file,field,value in [('summary.json','stage_passed',False),('summary.json','completed_model_calls',35),
                                 ('integrity-check.json','audit_processes',1),('ci-before-dispatch.json','headSha','b'*40)]:
            def read(name):
                record=original(name)
                if name==folder+file:record[field]=value
                return record
            with self.subTest(file=file,field=field),patch.object(stage,'read',side_effect=read):
                with self.assertRaises(ValueError):stage.verify_prerequisite()

    def test_complete_runner_dispatches_only_inputs_and_all_49_slots(self):
        stage.prepare(PROFILE,self.local,self.freeze);plan=stage.load(self.local,self.freeze)
        prior={r['case_id']:r for r in plan['prior_replay']};by_input={stage.canonical(c['input']):c for c in plan['cases']}
        seconds=[0.0];base=datetime.now(timezone.utc)+timedelta(seconds=1)
        def dispatch(data,profile,arm):
            self.assertEqual({'category','excerpt'},set(data));self.assertEqual(PROFILE,profile);self.assertEqual('treatment',arm)
            self.assertTrue((stage.CLAIM_ROOT/(stage.IDENTITY+'.json')).exists());seconds[0]+=1
            return good_observation(by_input[stage.canonical(data)],prior)
        def sleep(duration):seconds[0]+=duration
        with patch.object(stage,'require_ready',return_value='a'*40),patch.object(stage.candidate.proxy,'credentials',return_value='unused'), \
             patch.object(stage,'now',side_effect=lambda:(base+timedelta(seconds=seconds[0])).isoformat()), \
             patch.object(stage.time,'monotonic',side_effect=lambda:seconds[0]),patch.object(stage.time,'sleep',side_effect=sleep) as sleeper, \
             patch.object(stage.observed,'execute_one',side_effect=dispatch) as worker,patch('builtins.print'):
            result=stage.run(self.local,self.freeze,{})
        self.assertEqual(49,worker.call_count);self.assertEqual(48,sleeper.call_count)
        self.assertTrue(all(call.args==(31.0,) for call in sleeper.call_args_list));self.assertTrue(result['stage_passed'])
        self.assertEqual(result,stage.audit(self.local,self.freeze)[0])

    def test_zero_journal_interruption_consumes_attempt(self):
        stage.prepare(PROFILE,self.local,self.freeze)
        with patch.object(stage,'require_ready',return_value='a'*40),patch.object(stage.candidate.proxy,'credentials',return_value='unused'), \
             patch.object(stage.observed,'execute_one',side_effect=RuntimeError('simulated interruption')) as worker:
            with self.assertRaises(RuntimeError):stage.run(self.local,self.freeze,{})
            with self.assertRaises(FileExistsError):stage.run(self.local,self.freeze,{})
            self.assertEqual(1,worker.call_count)
        self.assertEqual(b'',(self.local/'trials.jsonl').read_bytes())
        with self.assertRaises(ValueError):stage.audit(self.local,self.freeze)

    def test_source_recheck_stops_before_second_dispatch(self):
        stage.prepare(PROFILE,self.local,self.freeze);observation=good_observation(stage.cases()[0])
        original=stage.load;count=[0]
        def load(*args):
            count[0]+=1
            if count[0]==4:raise ValueError('simulated source drift')
            return original(*args)
        with patch.object(stage,'load',side_effect=load),patch.object(stage,'require_ready',return_value='a'*40), \
             patch.object(stage.candidate.proxy,'credentials',return_value='unused'),patch.object(stage.time,'sleep'), \
             patch.object(stage.observed,'execute_one',return_value=observation) as worker,patch('builtins.print'):
            with self.assertRaises(ValueError):stage.run(self.local,self.freeze,{})
            self.assertEqual(1,worker.call_count)

    def test_runner_retains_failure_and_audit_rejects_tampering(self):
        stage.prepare(PROFILE,self.local,self.freeze)
        failure={'outcome':'adapter_failure','result':None,'diagnostics':stage.observer.diagnostic('catalog','http_status',503)}
        with patch.object(stage,'require_ready',return_value='a'*40),patch.object(stage.candidate.proxy,'credentials',return_value='unused'), \
             patch.object(stage.observed,'execute_one',return_value=failure) as worker,patch('builtins.print'):
            result=stage.run(self.local,self.freeze,{})
        self.assertEqual(1,worker.call_count);self.assertEqual(48,result['unrun_model_calls'])
        self.assertEqual(result,stage.audit(self.local,self.freeze)[0])
        path=self.local/'experiment-started.json';raw=path.read_bytes();marker=json.loads(raw);marker['head_sha']='b'*40
        path.write_text(json.dumps(marker))
        with self.assertRaises(ValueError):stage.audit(self.local,self.freeze)
        path.write_bytes(raw);journal=self.local/'trials.jsonl';row=json.loads(journal.read_text());row['diagnostics']['completion_delivery']='indeterminate'
        journal.write_text(json.dumps(row)+'\n')
        with self.assertRaises(ValueError):stage.audit(self.local,self.freeze)

    def test_harmful_checker_change_is_recorded_and_vetoes_pass(self):
        plan=stage.plan_for(PROFILE);rows=complete_rows(plan)
        i=next(i for i,c in enumerate(plan['cases']) if c['reference']['decision']=='relevant')
        reply=response();reply['choices'][0]['message']['content']=json.dumps({'decision':'relevant','evidence':'unsupported excerpt','fact':'unknown'})
        rows[i]['result']=stage.observer.validate_response(reply,plan['cases'][i]['input'],PROFILE,'treatment',1)
        result=stage.summarize(plan,rows)
        self.assertFalse(result['stage_passed']);self.assertEqual(1,result['harmful_checker_changes'])
