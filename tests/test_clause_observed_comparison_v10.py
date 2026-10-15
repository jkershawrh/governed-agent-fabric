import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import clause_observed_comparison_v10 as study
from test_clause_transport_observation_v1 import PROFILE, response


def success(data, arm):
    result = study.observer.validate_response(response(), data, PROFILE, arm, 1.0)
    return {'outcome':'completed','result':result,'diagnostics':None}


def complete_rows(plan):
    start = datetime.now(timezone.utc)
    selected = {c['id']:c for c in plan['cases']}
    rows = []
    for i,slot in enumerate(plan['slots']):
        at = start+timedelta(seconds=33*i)
        rows.append(dict(case_id=slot['case_id'],arm=slot['arm'],started_at=at.isoformat(),
                         finished_at=(at+timedelta(seconds=1)).isoformat(),
                         **success(selected[slot['case_id']]['input'],slot['arm'])))
    return rows


class ObservedComparisonTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.local=self.root/'local';self.freeze=self.root/'freeze.json'
        for obj in (study,study.candidate):
            patcher=patch.object(obj,'CLAIM_ROOT',self.root/'claims');patcher.start();self.addCleanup(patcher.stop)

    def test_actual_dispatch_uses_observer_with_input_profile_arm_only(self):
        data=study.candidate.cases()[0]['input'];expected=success(data,'treatment')
        with patch.object(study.candidate,'execute_one',return_value={'outcome':'adapter_failure','result':None,'error_type':'CalledProcessError'}), \
             patch.object(study.observer,'run_worker',return_value=expected) as worker:
            actual=study.execute_one(data,PROFILE,'treatment')
        self.assertEqual(expected,actual)
        worker.assert_called_once_with(data,PROFILE,'treatment')

    def test_safe_failure_survives_without_old_exception_name(self):
        data=study.candidate.cases()[0]['input']
        expected={'outcome':'adapter_failure','result':None,'diagnostics':study.observer.diagnostic('completion','timeout')}
        with patch.object(study.candidate,'execute_one',return_value={'outcome':'adapter_failure','result':None,'error_type':'CalledProcessError'}), \
             patch.object(study.observer,'run_worker',return_value=expected):
            actual=study.execute_one(data,PROFILE,'control')
        self.assertEqual(expected,actual)

    def test_malicious_or_invalid_receipts_become_bounded_uncertainty(self):
        data=study.candidate.cases()[0]['input'];bad=success(data,'control');bad['result']['usage']['total_tokens']=99999
        values=[bad,{'outcome':'adapter_failure','result':None,'diagnostics':{'phase':'completion','category':'private body','http_status':503,'completion_delivery':'indeterminate'}}]
        for value in values:
            with patch.object(study.candidate,'execute_one',return_value=value),patch.object(study.observer,'run_worker',return_value=value):
                actual=study.execute_one(data,PROFILE,'control')
            self.assertEqual(study.observer.uncertain('invalid_worker_protocol'),actual)

    def test_scoring_is_unchanged_for_complete_successful_observations(self):
        plan=study.candidate.plan_for(PROFILE);rows=complete_rows(plan)
        legacy=[dict({k:v for k,v in r.items() if k!='diagnostics'},error_type=None) for r in rows]
        expected=study.candidate.summarize(plan,legacy);actual=study.summarize(plan,rows)
        for field in ('planned_cases','planned_model_calls','completed_model_calls','arm_statistics','treatment_regressions','baseline','stage_passed','treatment_advantage_observed'):
            self.assertEqual(expected[field],actual[field])
        self.assertEqual(36,actual['completed_model_calls']);self.assertFalse(actual['eligible'])

    def test_failed_slot_preserves_diagnostics_and_full_denominator(self):
        plan=study.candidate.plan_for(PROFILE);row=complete_rows(plan)[0]
        row.update(outcome='adapter_failure',result=None,diagnostics=study.observer.diagnostic('catalog','http_status',503))
        actual=study.summarize(plan,[row])
        self.assertEqual((36,1,0,35),(actual['planned_model_calls'],actual['attempted_model_slots'],actual['completed_model_calls'],actual['unrun_model_calls']))
        self.assertEqual(row['diagnostics'],actual['failure_observation'])
        self.assertFalse(actual['stage_passed']);self.assertEqual(18,len(actual['baseline']))

    def test_incomplete_reordered_badly_paced_and_forged_journals_refused(self):
        plan=study.candidate.plan_for(PROFILE);rows=complete_rows(plan)
        variants=[rows[:-1],list(reversed(rows)),rows+[rows[-1]]]
        bad=copy.deepcopy(rows);bad[1]['started_at']=bad[0]['finished_at'];variants.append(bad)
        bad=copy.deepcopy(rows);bad[0]['diagnostics']={'category':'private body'};variants.append(bad)
        bad=copy.deepcopy(rows);bad[0]['result']['reported_model']='other';variants.append(bad)
        for value in variants:
            with self.assertRaises(ValueError): study.summarize(plan,value)

    def test_freeze_binds_new_sources_and_preserves_exact_old_plan(self):
        study.prepare(PROFILE,self.local,self.freeze);record=json.loads(self.freeze.read_text())
        self.assertEqual(study.candidate.plan_for(PROFILE),study.load(self.local,self.freeze))
        self.assertIn('clause_observed_comparison_v10.py',record['source_sha256'])
        self.assertNotIn(PROFILE['api_base'],self.freeze.read_text())

    def test_boolean_budget_and_plan_changes_refused(self):
        study.prepare(PROFILE,self.local,self.freeze);raw=self.freeze.read_bytes()
        record=json.loads(raw);record['automatic_retries']=False;self.freeze.write_text(json.dumps(record))
        with self.assertRaises(ValueError):study.load(self.local,self.freeze)
        self.freeze.write_bytes(raw);path=self.local/'plan.json';plan=json.loads(path.read_text());plan['slots'].reverse();path.write_text(json.dumps(plan))
        with self.assertRaises(ValueError):study.load(self.local,self.freeze)

    def test_stable_claim_refuses_another_directory_or_refreeze(self):
        study.prepare(PROFILE,self.local,self.freeze);study.claim(self.local,self.freeze,'a'*40)
        self.assertTrue((study.CLAIM_ROOT/(study.IDENTITY+'.json')).exists())
        other=self.root/'other';other.mkdir()
        with self.assertRaises(FileExistsError):study.claim(other,self.freeze,'a'*40)
        with self.assertRaises(FileExistsError):study.prepare(PROFILE,self.root/'again',self.root/'again.json')

    def test_ci_refusal_prevents_claim_and_dispatch(self):
        study.prepare(PROFILE,self.local,self.freeze)
        with patch.object(study.candidate,'run',return_value={}), \
             patch.object(study,'require_ready',side_effect=ValueError('CI failed')) as ready, \
             patch.object(study,'execute_one') as worker:
            with self.assertRaises(ValueError):study.run(self.local,self.freeze,{})
            ready.assert_called_once();worker.assert_not_called()
        self.assertFalse((study.CLAIM_ROOT/(study.IDENTITY+'.json')).exists())

    def test_runner_stops_on_first_failure_and_never_retries(self):
        study.prepare(PROFILE,self.local,self.freeze)
        receipt={'outcome':'adapter_failure','result':None,'diagnostics':study.observer.diagnostic('completion','timeout')}
        with patch.object(study.candidate,'run',return_value={}),patch.object(study,'require_ready',return_value='a'*40), \
             patch.object(study.candidate.proxy,'credentials',return_value='unused'), \
             patch.object(study,'execute_one',return_value=receipt) as worker:
            result=study.run(self.local,self.freeze,{})
        self.assertEqual(1,worker.call_count)
        self.assertEqual(35,result['unrun_model_calls'])
        self.assertEqual(result,study.audit(self.local,self.freeze)[0])

    def test_complete_runner_dispatches_all_slots_with_completion_pacing(self):
        study.prepare(PROFILE,self.local,self.freeze)
        seconds=[0.0];base=datetime.now(timezone.utc)+timedelta(seconds=1)
        def dispatch(data,profile,arm):
            self.assertTrue((study.CLAIM_ROOT/(study.IDENTITY+'.json')).exists())
            seconds[0]+=1
            return success(data,arm)
        def sleep(duration): seconds[0]+=duration
        with patch.object(study,'require_ready',return_value='a'*40), \
             patch.object(study.candidate.proxy,'credentials',return_value='unused'), \
             patch.object(study,'now',side_effect=lambda:(base+timedelta(seconds=seconds[0])).isoformat()), \
             patch.object(study.time,'monotonic',side_effect=lambda:seconds[0]), \
             patch.object(study.time,'sleep',side_effect=sleep) as sleeper, \
             patch.object(study,'execute_one',side_effect=dispatch) as worker, \
             patch('builtins.print'):
            result=study.run(self.local,self.freeze,{})
        self.assertEqual(36,worker.call_count);self.assertEqual(35,sleeper.call_count)
        self.assertTrue(all(call.args==(31.0,) for call in sleeper.call_args_list))
        self.assertEqual((36,0),(result['completed_model_calls'],result['unrun_model_calls']))
        self.assertEqual(18,len(result['baseline']))
        self.assertEqual(result,study.audit(self.local,self.freeze)[0])

    def test_zero_journal_interruption_consumes_attempt(self):
        study.prepare(PROFILE,self.local,self.freeze)
        with patch.object(study,'require_ready',return_value='a'*40), \
             patch.object(study.candidate.proxy,'credentials',return_value='unused'), \
             patch.object(study,'execute_one',side_effect=RuntimeError('simulated interruption')) as worker:
            with self.assertRaises(RuntimeError):study.run(self.local,self.freeze,{})
            with self.assertRaises(FileExistsError):study.run(self.local,self.freeze,{})
            self.assertEqual(1,worker.call_count)
        self.assertEqual(b'',(self.local/'trials.jsonl').read_bytes())
        with self.assertRaises(ValueError):study.audit(self.local,self.freeze)

    def test_prerequisite_source_and_message_changes_refused(self):
        pins=dict(study.PREREQUISITES);pins[next(iter(pins))]='0'*64
        with patch.object(study,'PREREQUISITES',pins):
            with self.assertRaises(ValueError):study.prepare(PROFILE,self.local,self.freeze)
        study.prepare(PROFILE,self.local,self.freeze)
        with patch.object(study,'source_hashes',return_value={}):
            with self.assertRaises(ValueError):study.load(self.local,self.freeze)
        with patch.object(study.candidate,'build_messages',return_value=[{'role':'system','content':'changed'}]):
            with self.assertRaises(ValueError):study.load(self.local,self.freeze)

    def test_deadline_and_unsafe_delivery_are_not_success(self):
        plan=study.candidate.plan_for(PROFILE);row=complete_rows(plan)[0]
        row.update(study.observer.uncertain('worker_deadline','completion','deadline_exceeded'))
        result=study.summarize(plan,[row]);self.assertFalse(result['stage_passed'])
        self.assertEqual('indeterminate',result['failure_observation']['completion_delivery'])
        row['diagnostics']['completion_delivery']='not_attempted'
        with self.assertRaises(ValueError):study.summarize(plan,[row])

    def test_source_is_rechecked_before_the_next_worker(self):
        study.prepare(PROFILE,self.local,self.freeze)
        original=study.load;count=[0]
        def load(*args):
            count[0]+=1
            if count[0]==4:raise ValueError('simulated source drift before second slot')
            return original(*args)
        data=study.candidate.cases()[0]['input']
        with patch.object(study,'load',side_effect=load),patch.object(study,'require_ready',return_value='a'*40), \
             patch.object(study.candidate.proxy,'credentials',return_value='unused'),patch.object(study.time,'sleep'), \
             patch.object(study,'execute_one',return_value=success(data,'control')) as worker,patch('builtins.print'):
            with self.assertRaises(ValueError):study.run(self.local,self.freeze,{})
            self.assertEqual(1,worker.call_count)
        self.assertEqual(1,len((self.local/'trials.jsonl').read_text().splitlines()))
