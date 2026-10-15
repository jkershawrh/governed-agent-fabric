import copy
from datetime import datetime, timedelta, timezone
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import clause_context_experiment_v9 as experiment
import clause_decision_experiment_v8 as previous
import clause_evidence_composition as v7

NOTICE = 'Notice Period To Terminate Renewal'
PROFILE = {'id': 'test', 'api_base': 'https://example.test/v1', 'model': 'test',
           'system_fingerprint': 'test-fp', 'max_tokens': 128, 'timeout_seconds': 30}
DATA = {'category': NOTICE, 'excerpt': 'This agreement automatically renews unless a party provides a thirty-day notice.'}
RAW = {'decision': 'relevant', 'evidence': 'a thirty-day notice', 'fact': '30 days'}


def response(raw=RAW):
    return {'model': 'test', 'system_fingerprint': 'test-fp',
            'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'content': json.dumps(raw)}}],
            'usage': {'prompt_tokens': 200, 'completion_tokens': 30, 'total_tokens': 230}}


def completion(data=DATA, arm='treatment', raw=RAW):
    with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '1'}), \
         patch.object(experiment.proxy, 'request', side_effect=[{'data': [{'id': 'test'}]}, response(raw)]):
        return experiment.complete(data, PROFILE, arm)


class ContextExperimentTests(unittest.TestCase):
    def test_both_transport_arms_use_the_repaired_checker(self):
        for arm in ('control', 'treatment'):
            result = completion(arm=arm)
            self.assertEqual({'decision': 'relevant'}, result['answer'])
            self.assertEqual(v7.check(DATA, RAW)['evidence_check'], result['evidence_check'])
            self.assertEqual(RAW, result['model_evidence'])
            self.assertFalse(result['authorizes_execution'])
            expected = 'public-clause-renewal-policy-v8+composition-v7' if arm == 'control' else 'public-clause-visible-term-v9+composition-v7'
            self.assertEqual(expected, result['procedure_revision'])

    def test_selected_arm_messages_are_the_actual_transport_payload(self):
        messages = [{'role': 'system', 'content': 'sentinel'}, {'role': 'user', 'content': 'input-only'}]
        with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '1'}), \
             patch.object(experiment, 'build_messages', return_value=messages) as builder, \
             patch.object(experiment.proxy, 'request', side_effect=[{'data': [{'id': 'test'}]}, response()]) as transport:
            experiment.complete(DATA, PROFILE, 'treatment')
        builder.assert_called_once_with(DATA, 'treatment')
        body = transport.call_args_list[1].args[2]
        self.assertEqual(messages, body['messages'])
        self.assertEqual((0, 0, False, 128), (body['temperature'], body['seed'], body['stream'], body['max_tokens']))

    def test_unknown_arm_and_disabled_access_rejected_before_transport(self):
        with patch.object(experiment.proxy, 'request') as transport:
            with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '1'}):
                with self.assertRaises(ValueError):experiment.complete(DATA, PROFILE, 'unbound-arm')
            with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '0'}):
                with self.assertRaises(ValueError):experiment.complete(DATA, PROFILE, 'control')
            transport.assert_not_called()

    def test_prompt_contract_excludes_labels_and_preserves_governing_law(self):
        for arm in ('control', 'treatment'):
            with self.assertRaises(ValueError):experiment.build_messages(dict(DATA, reference={'decision':'irrelevant'}), arm)
            law = {'category': 'Governing Law', 'excerpt': 'This agreement is governed by Texas law.'}
            self.assertEqual(v7.build_messages(law), experiment.build_messages(law, arm))
        self.assertEqual(previous.build_messages(DATA, 'treatment'), experiment.build_messages(DATA, 'control'))
        self.assertNotEqual(experiment.build_messages(DATA, 'control'), experiment.build_messages(DATA, 'treatment'))
        messages = experiment.build_messages(DATA, 'treatment')
        self.assertEqual(DATA['excerpt'], json.loads(messages[-1]['content'])['excerpt'])
        self.assertEqual({'category','definition','excerpt'}, set(json.loads(messages[-1]['content'])))

    def test_response_identity_schema_finish_and_token_failures_stop(self):
        bad = []
        for key,value in [('model','other'),('system_fingerprint','other'),('choices',[])]:
            r=response();r[key]=value;bad.append(r)
        r=response();r['choices'][0]['finish_reason']='length';bad.append(r)
        r=response();r['choices'][0]['message']['content']='{"decision":"relevant"}';bad.append(r)
        for usage in ({}, {'prompt_tokens':True,'completion_tokens':1,'total_tokens':2},
                      {'prompt_tokens':200,'completion_tokens':129,'total_tokens':329},
                      {'prompt_tokens':4000,'completion_tokens':100,'total_tokens':4100},
                      {'prompt_tokens':200,'completion_tokens':30,'total_tokens':231}):
            r=response();r['usage']=usage;bad.append(r)
        for value in bad:
            with self.subTest(value=value), patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}), \
                 patch.object(experiment.proxy, 'request', side_effect=[{'data':[{'id':'test'}]},value]) as transport:
                with self.assertRaises(ValueError):experiment.complete(DATA,PROFILE,'treatment')
                self.assertEqual(2,transport.call_count)

    def test_catalog_ambiguity_and_changed_budget_prevent_completion(self):
        with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}):
            with patch.object(experiment.proxy,'request',return_value={'data':[{'id':'test'},{'id':'test'}]}) as transport:
                with self.assertRaises(ValueError):experiment.complete(DATA,PROFILE,'treatment')
                self.assertEqual(1,transport.call_count)
            with patch.object(experiment.proxy,'request') as transport:
                with self.assertRaises(ValueError):experiment.complete(DATA,dict(PROFILE,max_tokens=64),'treatment')
                transport.assert_not_called()

    def test_provider_usage_details_do_not_replace_required_counts(self):
        value=response();value['usage']['prompt_tokens_details']={'cached_tokens':0}
        with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}), \
             patch.object(experiment.proxy,'request',side_effect=[{'data':[{'id':'test'}]},value]):
            result=experiment.complete(DATA,PROFILE,'treatment')
        self.assertEqual({'prompt_tokens':200,'completion_tokens':30,'total_tokens':230},result['usage'])

    def test_cases_and_counterbalanced_plan_are_complete(self):
        cases=experiment.cases();plan=experiment.plan_for(PROFILE)
        self.assertEqual(18,len(cases));self.assertEqual(18,len({c['id'] for c in cases}))
        self.assertEqual(16,sum(c['origin']=='synthetic' for c in cases))
        self.assertEqual(36,len(plan['slots']))
        for i,case in enumerate(cases):
            slots=plan['slots'][i*2:i*2+2]
            self.assertEqual([case['id'],case['id']],[s['case_id'] for s in slots])
            self.assertEqual(['control','treatment'] if i%2==0 else ['treatment','control'],[s['arm'] for s in slots])
        self.assertEqual({'decision':'irrelevant'},cases[-2]['reference'])
        self.assertEqual({'decision':'needs_review'},cases[-1]['reference'])

    def test_development_adjudication_retains_every_original_and_public_reference(self):
        cases = experiment.cases()
        self.assertEqual(18, len(cases))
        self.assertEqual(previous.cases()[-2:], cases[-2:])
        old = {c['id']: c for c in previous.cases()[:12]}
        for case in cases[:16]:
            self.assertEqual('authored-visible-term-context-v9', case['development_reference']['version'])
            if case['id'] in old:
                self.assertEqual(old[case['id']]['input'], case['input'])
                self.assertEqual(old[case['id']]['reference']['decision'],
                                 case['development_reference']['original_expected_decision'])
        context = next(c for c in cases if c['id'] == 'AUTHORED-V8-automatic-continuation')
        self.assertEqual({'decision':'needs_review'}, context['reference'])
        self.assertEqual({'decision':'relevant'}, old[context['id']]['reference'])
        self.assertEqual(5, sum(c['reference']['decision']=='needs_review' for c in cases))

    def test_reference_artifact_and_all_review_source_bytes_are_bound(self):
        self.assertEqual(18, len(experiment.cases()))
        record = json.loads((experiment.ROOT / experiment.CASE_FILE).read_text())
        with tempfile.TemporaryDirectory() as d, patch.object(experiment, 'ROOT', Path(d)):
            target = Path(d) / experiment.CASE_FILE
            target.parent.mkdir(parents=True)
            for name in record['source_sha256']:
                destination = Path(d) / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((previous.ROOT / name).read_bytes())
            original = (previous.ROOT / experiment.CASE_FILE).read_bytes()
            target.write_bytes(original)
            self.assertEqual(18, len(experiment.cases()))
            for change in ('status', 'decision', 'original', 'public', 'missing', 'duplicate'):
                edited = copy.deepcopy(record)
                if change == 'status': edited['status'] = 'proposed'
                elif change == 'decision': edited['cases'][0]['reference']['decision'] = 'irrelevant'
                elif change == 'original': edited['cases'][0]['development_reference']['original_expected_decision'] = 'irrelevant'
                elif change == 'public': edited['cases'][-2]['reference']['decision'] = 'relevant'
                elif change == 'missing': edited['cases'].pop()
                else: edited['cases'][1] = edited['cases'][0]
                target.write_text(json.dumps(edited))
                with self.subTest(change=change), self.assertRaises(ValueError): experiment.cases()
            target.write_bytes(original)
            for name in record['source_sha256']:
                source = Path(d) / name
                saved = source.read_bytes(); source.write_bytes(saved + b' ')
                with self.subTest(source=name), self.assertRaises(ValueError): experiment.cases()
                source.write_bytes(saved)

    def test_freeze_refuses_source_plan_messages_and_profile_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            local,freeze=Path(d)/'local',Path(d)/'freeze.json'
            experiment.prepare(PROFILE,local,freeze)
            original=(local/'plan.json').read_bytes()
            plan=experiment.load(local,freeze)
            self.assertNotIn('api_base',json.loads(freeze.read_text())['profile'])
            for change in ('profile','messages','order'):
                altered=copy.deepcopy(plan)
                if change=='profile':altered['profile']['max_tokens']=64
                elif change=='messages':altered['slots'][0]['messages_sha256']='0'*64
                else:altered['slots'].reverse()
                (local/'plan.json').write_text(json.dumps(altered))
                with self.assertRaises(ValueError):experiment.load(local,freeze)
                (local/'plan.json').write_bytes(original)
            with patch.object(experiment,'source_hashes',return_value={}):
                with self.assertRaises(ValueError):experiment.load(local,freeze)
            with self.assertRaises(FileExistsError):experiment.prepare(PROFILE,local,freeze)

    def test_shared_claim_consumes_even_zero_journal_attempt(self):
        with tempfile.TemporaryDirectory() as d, patch.object(experiment,'CLAIM_ROOT',Path(d)/'claims'):
            local,freeze=Path(d)/'local',Path(d)/'freeze.json'
            experiment.prepare(PROFILE,local,freeze);experiment.claim(local,freeze)
            other=Path(d)/'other';other.mkdir()
            with self.assertRaises(FileExistsError):experiment.claim(other,freeze)
            self.assertFalse((local/'trials.jsonl').exists())

    def test_public_freeze_metadata_is_consistent_with_executable_plan(self):
        with tempfile.TemporaryDirectory() as d:
            local,freeze=Path(d)/'local',Path(d)/'freeze.json'
            experiment.prepare(PROFILE,local,freeze);record=json.loads(freeze.read_text())
            for field,value in [('profile',dict(record['profile'],model='other')),
                                ('destination_sha256','0'*64),('at','2026-10-15T00:00:00'),('undeclared',True)]:
                altered=copy.deepcopy(record);altered[field]=value;freeze.write_text(json.dumps(altered))
                with self.subTest(field=field),self.assertRaises(ValueError):experiment.load(local,freeze)

    def test_audit_requires_matching_valid_claim_and_post_claim_rows(self):
        with tempfile.TemporaryDirectory() as d, patch.object(experiment,'CLAIM_ROOT',Path(d)/'claims'):
            local,freeze=Path(d)/'local',Path(d)/'freeze.json'
            experiment.prepare(PROFILE,local,freeze);marker=experiment.claim(local,freeze)
            plan=experiment.load(local,freeze);at=datetime.fromisoformat(marker['at'])+timedelta(seconds=1)
            row={'case_id':plan['slots'][0]['case_id'],'arm':plan['slots'][0]['arm'],'started_at':at.isoformat(),
                 'finished_at':(at+timedelta(seconds=40)).isoformat(),'outcome':'deadline_exceeded',
                 'result':None,'error_type':'TimeoutExpired'}
            journal=local/'trials.jsonl';journal.write_text(json.dumps(row)+'\n')
            self.assertEqual(35,experiment.audit(local,freeze)[0]['unrun_model_calls'])
            shared=experiment.CLAIM_ROOT/(experiment.sha(freeze)+'.json')
            for change in ('schema','extra','time'):
                changed=copy.deepcopy(marker)
                if change=='schema':changed['schema_version']='other'
                elif change=='extra':changed['unexpected']=True
                else:changed['at']=(at+timedelta(days=1)).isoformat()
                for p in (local/'experiment-started.json',shared):p.write_text(json.dumps(changed))
                with self.subTest(change=change),self.assertRaises(ValueError):experiment.audit(local,freeze)

    def test_claim_cannot_predate_the_frozen_protocol(self):
        with tempfile.TemporaryDirectory() as d, patch.object(experiment,'CLAIM_ROOT',Path(d)/'claims'):
            local, freeze = Path(d)/'local', Path(d)/'freeze.json'
            experiment.prepare(PROFILE,local,freeze); marker = experiment.claim(local,freeze)
            plan = experiment.load(local,freeze)
            at = datetime.fromisoformat(marker['at']) + timedelta(seconds=1)
            row = {'case_id':plan['slots'][0]['case_id'],'arm':plan['slots'][0]['arm'],
                   'started_at':at.isoformat(),'finished_at':(at+timedelta(seconds=40)).isoformat(),
                   'outcome':'deadline_exceeded','result':None,'error_type':'TimeoutExpired'}
            (local/'trials.jsonl').write_text(json.dumps(row)+'\n')
            marker['at'] = (datetime.fromisoformat(json.loads(freeze.read_text())['at'])-timedelta(seconds=1)).isoformat()
            for path in (local/'experiment-started.json', experiment.CLAIM_ROOT/(experiment.sha(freeze)+'.json')):
                path.write_text(json.dumps(marker))
            with self.assertRaises(ValueError): experiment.audit(local,freeze)

    def test_prompt_examples_are_source_valid_and_distinct_from_evaluation_inputs(self):
        evaluation_inputs = {experiment.pipeline.digest(c['input']) for c in experiment.cases()}
        for arm in ('control','treatment'):
            messages = experiment.build_messages(DATA,arm)
            for i,message in enumerate(messages[:-1]):
                if message['role'] != 'user': continue
                example = json.loads(message['content'])
                data = {k:example[k] for k in ('category','excerpt')}
                self.assertNotIn(experiment.pipeline.digest(data),evaluation_inputs)
                raw = json.loads(messages[i+1]['content'])
                checked = v7.check(data,raw)
                self.assertEqual(raw['decision'],checked['answer']['decision'])
                if raw['evidence'] is not None:self.assertIn(raw['evidence'],data['excerpt'])

    def test_complete_gate_distinguishes_tie_regression_and_checker_harm(self):
        plan = experiment.plan_for(PROFILE)
        cases = {c['id']:c for c in plan['cases']}
        rows = []; at = datetime(2026,10,15,tzinfo=timezone.utc)
        for slot in plan['slots']:
            case = cases[slot['case_id']]
            raw = {'decision':case['reference']['decision'],'evidence':None,'fact':None}
            if raw['decision']=='relevant':
                raw.update(evidence=case['input']['excerpt'],
                           fact=re.findall(r'(?:sixty|thirty|ninety) days',case['input']['excerpt'])[-1])
            rows.append(dict(slot, started_at=at.isoformat(),finished_at=(at+timedelta(seconds=1)).isoformat(),
                             outcome='completed',result=completion(case['input'],slot['arm'],raw),error_type=None))
            rows[-1].pop('messages_sha256');at+=timedelta(seconds=32)
        summary=experiment.summarize(plan,rows)
        self.assertTrue(summary['stage_passed']);self.assertFalse(summary['treatment_advantage_observed'])
        self.assertEqual(18,summary['arm_statistics']['treatment']['final_correct'])
        self.assertEqual(13,summary['arm_statistics']['treatment']['automatic_completions'])
        self.assertEqual(5,summary['arm_statistics']['treatment']['correct_reviews'])
        broken=copy.deepcopy(rows)
        row=next(r for r in broken if r['arm']=='treatment' and cases[r['case_id']]['reference']['decision']=='relevant')
        row['result']=completion(cases[row['case_id']]['input'],'treatment',
                                 {'decision':'relevant','evidence':'absent evidence','fact':'30 days'})
        failed=experiment.summarize(plan,broken)
        self.assertFalse(failed['stage_passed'])
        self.assertEqual(17,failed['arm_statistics']['treatment']['final_correct'])
        self.assertEqual(1,failed['arm_statistics']['treatment']['harmful_checker_changes'])
        self.assertEqual([row['case_id']],failed['treatment_regressions'])

    def test_worker_deadline_and_failure_are_sanitized_and_not_retried(self):
        errors=[subprocess.TimeoutExpired('worker',40),subprocess.CalledProcessError(2,'worker',output='private')]
        for error in errors:
            with patch.object(experiment.subprocess,'run',side_effect=error) as worker:
                result=experiment.execute_one(DATA,PROFILE,'treatment')
                self.assertNotEqual('completed',result['outcome'])
                self.assertNotIn('private',json.dumps(result))
                self.assertEqual(1,worker.call_count)
                self.assertEqual(40,worker.call_args.kwargs['timeout'])
                payload=json.loads(worker.call_args.kwargs['input'])
                self.assertEqual({'data','profile','arm'},set(payload))
                self.assertEqual(DATA,payload['data'])

    def test_audit_reconstructs_complete_trace_and_preserves_task_failure(self):
        plan=experiment.plan_for(PROFILE)
        # Synthetic response fixture intentionally not a semantic-quality pass.
        rows=[];at=datetime(2026,10,15,tzinfo=timezone.utc)
        cases={c['id']:c for c in plan['cases']}
        for slot in plan['slots']:
            raw={'decision':'needs_review','fact':None,'evidence':None}
            value=completion(cases[slot['case_id']]['input'],slot['arm'],raw)
            rows.append({'case_id':slot['case_id'],'arm':slot['arm'],'started_at':at.isoformat(),
                         'finished_at':(at+timedelta(seconds=1)).isoformat(),
                         'outcome':'completed','result':value,'error_type':None})
            at+=timedelta(seconds=32)
        summary=experiment.summarize(plan,rows)
        self.assertFalse(summary['stage_passed']);self.assertEqual(36,summary['completed_model_calls'])
        self.assertEqual(0,summary['unrun_model_calls'])
        self.assertEqual(18,summary['arm_statistics']['treatment']['planned'])
        for change in ('extra','missing','order','trace','usage','identity','pace','deadline','timestamp'):
            altered=copy.deepcopy(rows)
            if change=='extra':altered.append(altered[0])
            elif change=='missing':altered.pop(0)
            elif change=='order':altered[0],altered[1]=altered[1],altered[0]
            elif change=='trace':altered[0]['result']['evidence_check']['status']='fabricated'
            elif change=='usage':altered[0]['result']['usage']['total_tokens']=231
            elif change=='identity':altered[0]['result']['reported_model']='other'
            elif change=='pace':altered[1]['started_at']=altered[0]['finished_at']
            elif change=='deadline':altered[0]['finished_at']=(datetime.fromisoformat(altered[0]['started_at'])+timedelta(seconds=41)).isoformat()
            else:altered[0]['started_at']='2026-10-15T00:00:00'
            with self.subTest(change=change),self.assertRaises(ValueError):experiment.summarize(plan,altered)
        failed=copy.deepcopy(rows[:1]);failed[0].update(outcome='deadline_exceeded',result=None,error_type='TimeoutExpired')
        partial=experiment.summarize(plan,failed)
        self.assertFalse(partial['stage_passed']);self.assertEqual(35,partial['unrun_model_calls'])


if __name__=='__main__':unittest.main()
