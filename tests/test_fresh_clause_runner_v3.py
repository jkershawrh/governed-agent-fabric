"""Synthetic adopted cohorts only; never read new public case content."""
import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fresh_clause_runner_v3 as stage
from test_clause_transport_observation_v1 import response as fixture_response

PROFILE=dict(stage.development.read('evidence/clause-combined-development-v13/pre-run-freeze.json')['profile'],
             api_base='https://example.invalid/v1')


def observation(case, correct=True):
    response=fixture_response()
    response.update(model=PROFILE['model'],system_fingerprint=PROFILE['system_fingerprint'])
    raw={'decision':'relevant','evidence':case['input']['excerpt'],'fact':'Texas'} if correct else {
        'decision':'irrelevant','evidence':None,'fact':None}
    response['choices'][0]['message']['content']=json.dumps(raw)
    result=stage.development.worker.validate_response(response,case['input'],PROFILE,1)
    return {'outcome':'completed','result':result,'diagnostics':None}


class FreshStageV3Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.local=self.root/'qualification';self.freeze=self.root/'qualification.json'
        self.source=self.root/'fixture-source.txt';self.source.write_text('synthetic source')
        self.groups={}
        for group in ('qualification','confirmation'):
            self.groups[group]=[{'id':group+'-'+str(i),'origin':'actual-exposed',
                'input':{'category':'Governing Law','excerpt':'Agreement '+group+'-'+str(i)+' is governed by Texas law.'},
                'reference':{'decision':'relevant'},'reference_provenance':{'source_document':group+'-'+str(i)}} for i in range(40)]
        self.base=datetime.now(timezone.utc)+timedelta(seconds=1)
        for name,value in [('ROOT',self.root),('CLAIM_ROOT',self.root/'claims')]:
            p=patch.object(stage,name,value);p.start();self.addCleanup(p.stop)
        def foundation(profile):
            if stage.benchmark.digest(profile)!=stage.benchmark.digest(PROFILE):raise ValueError('Profile changed')
            return {'cohorts':copy.deepcopy(self.groups),'adoption_sha256':'a'*64,'approval_sha256':'b'*64,
                    'source_sha256':{'fixture-source.txt':stage.sha(self.source)}}
        p=patch.object(stage,'foundation',side_effect=foundation);self.foundation=p.start();self.addCleanup(p.stop)

    def prepared(self, name='qualification', prior=None):
        local=self.root/name;frozen=self.root/(name+'.json')
        stage.prepare(name,PROFILE,local,frozen,prior=prior)
        return local,frozen

    def rows(self,plan):
        return [dict(case_id=c['id'],started_at=(self.base+timedelta(seconds=33*i)).isoformat(),
                     finished_at=(self.base+timedelta(seconds=33*i+1)).isoformat(),**observation(c))
                for i,c in enumerate(plan['cases'])]

    def execute(self,local,freeze,*,wrong_first=False,base=None,failure=None,duration=1):
        plan=stage.load(local,freeze);clock=[0.0];start=base or self.base;count=[0]
        by_input={stage.benchmark.digest(c['input']):c for c in plan['cases']}
        def invoke(data,profile):
            self.assertEqual({'category','excerpt'},set(data));self.assertEqual(PROFILE,profile)
            self.assertTrue((stage.CLAIM_ROOT/(stage.cohort_key(plan)+'.json')).exists())
            count[0]+=1;clock[0]+=duration
            if isinstance(failure,BaseException):raise failure
            return copy.deepcopy(failure) if failure is not None else observation(by_input[stage.benchmark.digest(data)],not(wrong_first and count[0]==1))
        with patch.object(stage,'require_ready',return_value='c'*40),patch.object(stage,'credentials',return_value='unused'), \
             patch.object(stage,'now',side_effect=lambda:(start+timedelta(seconds=clock[0])).isoformat()), \
             patch.object(stage.time,'monotonic',side_effect=lambda:clock[0]), \
             patch.object(stage.time,'sleep',side_effect=lambda x:clock.__setitem__(0,clock[0]+x)) as sleep, \
             patch.object(stage,'execute_one',side_effect=invoke) as worker,patch('builtins.print'):
            result=stage.run(local,freeze,{})
        return result,worker.call_count,sleep.call_args_list

    def prior(self):
        local,frozen=self.prepared();self.execute(local,frozen)
        one=self.root/'audit-one';two=self.root/'audit-two'
        stage.write_audit(local,frozen,one);stage.write_audit(local,frozen,two)
        names=('summary.json','trials.jsonl','experiment-started.json')
        integrity=self.root/'qualification-integrity.json'
        integrity.write_text(json.dumps({'audit_processes':2,'all_three_artifacts_byte_identical':True,
            'freeze_sha256':stage.sha(frozen),'source_files':1,'sources_unchanged':True,
            'artifact_sha256':{name:stage.sha(local/name) for name in names}}))
        return {'local':str(local),'freeze':str(frozen),'integrity':str(integrity),'audit_one':str(one),'audit_two':str(two)}

    def test_complete_plan_binds_cohort_messages_and_fixed_denominators(self):
        plan=stage.plan_for('qualification',PROFILE)
        self.assertEqual(40,len(plan['cases']));self.assertEqual(40,len(plan['slots']));self.assertEqual(40,len(plan['baseline']))
        self.assertEqual([c['id'] for c in self.groups['qualification']],[c['id'] for c in plan['cases']])
        self.assertEqual(stage.development.worker.PROCEDURE,plan['slots'][0]['procedure_revision'])
        self.assertEqual(stage.benchmark.digest(stage.development.worker.build_messages(plan['cases'][0]['input'])),plan['slots'][0]['messages_sha256'])
        for value in ('other',None):
            with self.assertRaises(ValueError):stage.plan_for(value,PROFILE)
        self.groups['qualification'].pop()
        with self.assertRaises(ValueError):stage.plan_for('qualification',PROFILE)

    def test_freeze_and_reconstruction_reject_changed_inputs_sources_and_messages(self):
        local,frozen=self.prepared();record=json.loads(frozen.read_text())
        self.assertEqual((40,40,0,31,40),(record['planned_model_calls'],record['planned_baseline_decisions'],record['automatic_retries'],record['completion_gap_seconds'],record['worker_deadline_seconds']))
        self.assertNotIn(PROFILE['api_base'],frozen.read_text())
        self.assertEqual(stage.plan_for('qualification',PROFILE),stage.load(local,frozen))
        with patch.object(stage.development.worker,'build_messages',return_value=[]):
            with self.assertRaises(ValueError):stage.load(local,frozen)
        self.source.write_text('changed')
        with self.assertRaises(ValueError):stage.load(local,frozen)

    def test_missing_adoption_changed_profile_and_invalid_prior_refuse_before_preparation(self):
        with patch.object(stage,'foundation',side_effect=ValueError('No adopted references')):
            with self.assertRaises(ValueError):self.prepared()
        self.assertFalse(self.local.exists())
        with self.assertRaises(ValueError):stage.prepare('qualification',dict(PROFILE,model='other'),self.local,self.freeze)
        with self.assertRaises(ValueError):stage.plan_for('qualification',PROFILE,prior={'unneeded':True})
        with self.assertRaises(ValueError):stage.plan_for('confirmation',PROFILE)

    def test_complete_quality_result_and_failed_quality_keep_all_eighty_decisions(self):
        plan=stage.plan_for('qualification',PROFILE);rows=self.rows(plan);good=stage.summarize(plan,rows)
        self.assertTrue(good['stage_passed']);self.assertEqual(40,good['final_correct'])
        self.assertEqual(80,good['completed_decisions']);self.assertEqual(40,len(good['baseline']))
        self.assertFalse(good['eligible']);self.assertFalse(good['authorizes_execution'])
        rows[0].update(observation(plan['cases'][0],False));bad=stage.summarize(plan,rows)
        self.assertFalse(bad['stage_passed']);self.assertEqual(39,bad['final_correct']);self.assertEqual(80,bad['completed_decisions'])

    def test_mechanical_stop_keeps_baselines_and_all_unrun_slots(self):
        plan=stage.plan_for('qualification',PROFILE);row=self.rows(plan)[0]
        row.update(stage.development.observer.uncertain('worker_deadline','completion','deadline_exceeded'))
        summary=stage.summarize(plan,[row])
        self.assertEqual((40,1,0,39,40),(summary['planned_model_calls'],summary['attempted_model_slots'],summary['completed_model_calls'],summary['unrun_model_calls'],summary['completed_baseline_decisions']))
        self.assertEqual(39,len(summary['unrun_case_ids']));self.assertFalse(summary['stage_passed'])

    def test_strict_audit_rejects_partial_success_order_pacing_and_result_changes(self):
        plan=stage.plan_for('qualification',PROFILE);rows=self.rows(plan)
        changed=copy.deepcopy(rows);changed[1]['started_at']=changed[0]['finished_at']
        invalid=copy.deepcopy(rows);invalid[0]['result']['usage']['total_tokens']=99999
        for value in ([],rows[:-1],list(reversed(rows)),rows+[rows[-1]],changed,invalid):
            with self.subTest(length=len(value)),self.assertRaises(ValueError):stage.summarize(plan,value)
        changed_plan=copy.deepcopy(plan);changed_plan['cases'][0]['reference']={'decision':'irrelevant'}
        with self.assertRaises(ValueError):stage.summarize(changed_plan,rows)

    def test_failed_ci_prevents_claim_credentials_and_worker(self):
        local,frozen=self.prepared()
        with patch.object(stage,'require_ready',side_effect=ValueError('CI failed')),patch.object(stage,'execute_one') as worker,patch.object(stage,'credentials') as key:
            with self.assertRaises(ValueError):stage.run(local,frozen,{})
            worker.assert_not_called();key.assert_not_called()
        self.assertFalse(stage.CLAIM_ROOT.exists())

    def test_competing_cohort_claims_have_one_winner_and_new_directory_cannot_retry(self):
        from concurrent.futures import ThreadPoolExecutor
        local,frozen=self.prepared()
        def claim():
            try:stage.claim(local,frozen,'c'*40);return 'claimed'
            except FileExistsError:return 'refused'
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:claim(),range(2)))
        self.assertEqual(['claimed','refused'],sorted(results))
        with self.assertRaises(FileExistsError):stage.prepare('qualification',PROFILE,self.root/'again',self.root/'again.json')

    def test_runner_dispatches_only_inputs_and_continues_all_quality_errors(self):
        local,frozen=self.prepared();result,count,sleeps=self.execute(local,frozen,wrong_first=True)
        self.assertEqual(40,count);self.assertEqual(39,len(sleeps));self.assertTrue(all(c.args==(31.0,) for c in sleeps))
        self.assertFalse(result['stage_passed']);self.assertEqual(39,result['final_correct']);self.assertEqual(80,result['completed_decisions'])
        self.assertEqual(result,stage.audit(local,frozen)[0])

    def test_invalid_worker_receipt_and_parent_deadline_stop_without_retry(self):
        for label,value,duration in [('invalid',{'unexpected':True},1),('deadline',None,41),('transport',stage.development.observer.uncertain('worker_deadline','completion','deadline_exceeded'),1)]:
            with self.subTest(kind=label),patch.object(stage,'CLAIM_ROOT',self.root/(label+'-claims')):
                local=self.root/label;frozen=self.root/(label+'.json');stage.prepare('qualification',PROFILE,local,frozen)
                result,count,_=self.execute(local,frozen,failure=value,duration=duration)
                self.assertEqual(1,count);self.assertEqual(0,result['completed_model_calls']);self.assertEqual(39,result['unrun_model_calls'])
                self.assertEqual(40,len(result['baseline']));self.assertFalse(result['stage_passed'])

    def test_interrupted_dispatch_retains_consumed_claim_and_failure_without_resume(self):
        local,frozen=self.prepared()
        with self.assertRaises(KeyboardInterrupt):self.execute(local,frozen,failure=KeyboardInterrupt())
        failure=json.loads((local/'failure.json').read_text());self.assertTrue(failure['attempt_consumed']);self.assertFalse(failure['retry_permitted'])
        self.assertEqual(40,failure['planned_model_calls']);self.assertIsNotNone(failure['inflight_case_id'])
        with self.assertRaises(FileExistsError):self.execute(local,frozen)
        with self.assertRaises(ValueError):stage.audit(local,frozen)

    def test_reconstruction_is_exclusive_and_rejects_tampered_claim(self):
        local,frozen=self.prepared();self.execute(local,frozen)
        one=self.root/'one';two=self.root/'two';stage.write_audit(local,frozen,one);stage.write_audit(local,frozen,two)
        for name in ('summary.json','trials.jsonl','experiment-started.json'):
            self.assertEqual((one/name).read_bytes(),(two/name).read_bytes())
        with self.assertRaises(FileExistsError):stage.write_audit(local,frozen,one)
        marker=json.loads((local/'experiment-started.json').read_text());marker['head_sha']='d'*40
        (local/'experiment-started.json').write_text(json.dumps(marker))
        with self.assertRaises(ValueError):stage.audit(local,frozen)

    def test_confirmation_requires_complete_unchanged_two_audit_qualification(self):
        prior=self.prior();stage.plan_for('confirmation',PROFILE,prior)
        integrity=Path(prior['integrity']);original=integrity.read_bytes();record=json.loads(original)
        for field,value in [('audit_processes',1),('all_three_artifacts_byte_identical',False),('sources_unchanged',False)]:
            integrity.write_text(json.dumps(dict(record,**{field:value})))
            with self.subTest(field=field),self.assertRaises(ValueError):stage.plan_for('confirmation',PROFILE,prior)
        integrity.write_bytes(original)
        (Path(prior['audit_two'])/'summary.json').write_text('{}')
        with self.assertRaises(ValueError):stage.plan_for('confirmation',PROFILE,prior)

    def test_failed_qualification_never_allows_confirmation(self):
        local,frozen=self.prepared();self.execute(local,frozen,wrong_first=True)
        prior={'local':str(local),'freeze':str(frozen),'integrity':str(self.root/'missing'),'audit_one':str(self.root/'one'),'audit_two':str(self.root/'two')}
        with self.assertRaises(ValueError):stage.plan_for('confirmation',PROFILE,prior)

    def test_confirmation_preserves_interval_after_qualification_completion(self):
        prior=self.prior();previous=stage.audit(Path(prior['local']),Path(prior['freeze']))[1][-1]['finished_at']
        local,frozen=self.prepared('confirmation',prior=prior)
        result,count,sleeps=self.execute(local,frozen,base=datetime.fromisoformat(previous)-timedelta(seconds=10))
        self.assertTrue(result['stage_passed']);self.assertEqual(40,count);self.assertEqual(40,len(sleeps));self.assertEqual((41.0,),sleeps[0].args)
        first=json.loads((local/'trials.jsonl').read_text().splitlines()[0])
        self.assertGreaterEqual((datetime.fromisoformat(first['started_at'])-datetime.fromisoformat(previous)).total_seconds(),31)

    def test_source_change_after_first_request_refuses_second_dispatch(self):
        local,frozen=self.prepared();calls=[]
        def invoke(data,profile):
            calls.append(data)
            value=observation(self.groups['qualification'][0])
            self.source.write_text('changed after first request')
            return value
        with patch.object(stage,'require_ready',return_value='c'*40),patch.object(stage,'credentials',return_value='unused'), \
             patch.object(stage,'execute_one',side_effect=invoke),patch.object(stage.time,'sleep'),patch('builtins.print'):
            with self.assertRaises(ValueError):stage.run(local,frozen,{})
        self.assertEqual(1,len(calls))
        failure=json.loads((local/'failure.json').read_text())
        self.assertEqual(1,failure['journal_rows']);self.assertIsNone(failure['inflight_case_id'])
        self.assertEqual(39,len(failure['unrun_case_ids']));self.assertTrue(failure['attempt_consumed'])

    def test_confirmation_refuses_same_audit_directory_and_changed_original(self):
        prior=self.prior()
        with self.assertRaises(ValueError):stage.plan_for('confirmation',PROFILE,dict(prior,audit_two=prior['audit_one']))
        (Path(prior['local'])/'summary.json').write_text('{}')
        with self.assertRaises(ValueError):stage.plan_for('confirmation',PROFILE,prior)
