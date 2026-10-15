import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import clause_combined_worker_v13 as candidate
import clause_single_fact_v12 as old_prompt
import clause_evidence_term_scope_v1 as new_checker
import clause_context_experiment_v9 as previous
import clause_transport_observation_v1 as old
from test_clause_transport_observation_v1 import PROFILE,DATA,response,phases

ROOT=Path(candidate.__file__).parent
SENSITIVE='private-runtime-error-body'

def result():return candidate.validate_response(response(),DATA,PROFILE,1.0)
def events(value):return phases(4)+[{'event':'result','result':value}]
def encode(rows):return ''.join(json.dumps(r)+'\n' for r in rows)

class CombinedWorkerTests(unittest.TestCase):
    def test_actual_request_changes_only_renewal_system_policy(self):
        emitted=[]
        with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request',side_effect=[{'data':[{'id':'test'}]},response()]) as request:
            self.assertEqual(0,candidate.observe(DATA,PROFILE,emitted.append))
        body=request.call_args_list[1].args[2];original=previous.build_messages(DATA,'treatment')
        self.assertNotEqual(original[0],body['messages'][0])
        self.assertEqual(original[1:],body['messages'][1:])
        self.assertTrue(body['messages'][0]['content'].startswith(original[0]['content']))
        self.assertEqual(candidate.build_messages(DATA),body['messages'])
        self.assertEqual((128,0,0,False),(body['max_tokens'],body['temperature'],body['seed'],body['stream']))
        self.assertEqual(candidate.checker.SCHEMA,body['response_format']['json_schema']['schema'])
        self.assertEqual(2,request.call_count)

    def test_governing_law_messages_are_unchanged(self):
        data={'category':'Governing Law','excerpt':'The agreement is governed by the laws of Texas.'}
        self.assertEqual(previous.build_messages(data,'treatment'),candidate.build_messages(data))

    def test_input_metadata_is_refused_before_catalog(self):
        for key in ('case_id','reference','prior_answer'):
            bad=dict(DATA,**{key:'must-not-cross-input-boundary'})
            with self.assertRaises(ValueError):candidate.build_messages(bad)
            emitted=[]
            with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request') as request:
                self.assertEqual(2,candidate.observe(bad,PROFILE,emitted.append))
            request.assert_not_called();self.assertEqual('not_attempted',emitted[-1]['diagnostics']['completion_delivery'])

    def test_successful_receipt_has_new_exact_procedure(self):
        value=result();self.assertEqual('public-clause-single-fact-v13+explicit-monthly-scope-v1',value['procedure_revision']);candidate.validate_result(DATA,PROFILE,value)
        self.assertFalse(value['authorizes_execution'])

    def test_old_receipt_cannot_be_admitted_as_new_procedure(self):
        value=old.validate_response(response(),DATA,PROFILE,'treatment',1.0)
        with self.assertRaises(ValueError):candidate.validate_result(DATA,PROFILE,value)

    def test_result_round_trip_retains_new_procedure(self):
        value=result();decoded=candidate.decode_worker(encode(events(value)),0,DATA,PROFILE)
        self.assertEqual('completed',decoded['outcome']);self.assertEqual(candidate.PROCEDURE,decoded['result']['procedure_revision']);self.assertEqual(value,decoded['result'])

    def test_parent_refuses_old_procedure_even_with_valid_events(self):
        value=old.validate_response(response(),DATA,PROFILE,'treatment',1.0)
        self.assertEqual(old.uncertain('invalid_worker_protocol'),candidate.decode_worker(encode(events(value)),0,DATA,PROFILE))

    def test_parent_starts_new_worker_with_only_input_and_profile(self):
        value=result();completed=subprocess.CompletedProcess([],0,stdout=encode(events(value)),stderr=SENSITIVE)
        with patch.object(subprocess,'run',return_value=completed) as worker:actual=candidate.run_worker(DATA,PROFILE)
        args=worker.call_args;self.assertEqual([sys.executable,str(Path(candidate.__file__)),'_invoke'],args.args[0])
        self.assertEqual({'data':DATA,'profile':PROFILE},json.loads(args.kwargs['input']))
        self.assertEqual(40,args.kwargs['timeout']);self.assertFalse(args.kwargs['check']);self.assertEqual(value,actual['result'])
        self.assertNotIn(SENSITIVE,json.dumps(actual));self.assertEqual(1,worker.call_count)

    def test_timeout_retains_phase_and_does_not_retry(self):
        timeout=subprocess.TimeoutExpired([],40,output=encode(phases(3)),stderr=SENSITIVE)
        with patch.object(subprocess,'run',side_effect=timeout) as worker:actual=candidate.run_worker(DATA,PROFILE)
        self.assertEqual(old.uncertain('worker_deadline','completion','deadline_exceeded'),actual);self.assertEqual(1,worker.call_count)

    def test_safe_catalog_and_completion_failures_are_retained(self):
        for effects,phase,delivery in [([TimeoutError(SENSITIVE)],'catalog','not_attempted'),([{'data':[{'id':'test'}]},TimeoutError(SENSITIVE)],'completion','indeterminate')]:
            emitted=[]
            with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request',side_effect=effects):
                self.assertEqual(2,candidate.observe(DATA,PROFILE,emitted.append))
            actual=candidate.decode_worker(encode(emitted),2,DATA,PROFILE)
            self.assertEqual({'phase':phase,'category':'timeout','http_status':None,'completion_delivery':delivery},actual['diagnostics'])
            self.assertNotIn(SENSITIVE,json.dumps(emitted))

    def test_identity_schema_truncation_usage_and_elapsed_stay_guarded(self):
        for mutate in (lambda r:r.update(model='other'),lambda r:r.update(system_fingerprint='other'),lambda r:r['choices'][0].update(finish_reason='length'),lambda r:r.update(usage={'prompt_tokens':4000,'completion_tokens':128,'total_tokens':4128}),lambda r:r.update(usage={'prompt_tokens':200,'completion_tokens':True,'total_tokens':201}),lambda r:r['choices'][0]['message'].update(content='{"decision":"relevant"}')):
            raw=response();mutate(raw)
            with self.assertRaises((ValueError,KeyError)):candidate.validate_response(raw,DATA,PROFILE,1.0)
        with self.assertRaises(ValueError):candidate.validate_response(response(),DATA,PROFILE,41)

    def test_malformed_or_reordered_events_are_uncertain(self):
        value=result()
        for stdout,code in [('not-json\n',0),(encode(list(reversed(events(value)))),0),(encode(events(value)),2),(encode(events(value))+'extra',0)]:
            self.assertEqual(old.uncertain('invalid_worker_protocol'),candidate.decode_worker(stdout,code,DATA,PROFILE))

    def test_recorded_paraphrase_stays_rejected_and_literal_controls_supported(self):
        diagnostic=json.loads((ROOT/'evidence/clause-broader-development-v11/results/multiduration-failure-diagnosis.json').read_text())
        from clause_broader_development_v11 import cases
        data=next(c['input'] for c in cases() if c['id']==diagnostic['case_id'])
        for variant in diagnostic['variants']:
            actual=candidate.checker.check(data,variant['model_evidence'])
            self.assertEqual(variant['answer'],actual['answer']);self.assertEqual(variant['check_status'],actual['evidence_check']['status'])
        self.assertIs(candidate.checker,new_checker)

    def test_previous_module_behavior_is_not_mutated(self):
        before=previous.build_messages(DATA,'treatment');procedure=copy.deepcopy(previous.PROCEDURES)
        candidate.build_messages(DATA);result()
        self.assertEqual(before,previous.build_messages(DATA,'treatment'));self.assertEqual(procedure,previous.PROCEDURES);self.assertIs(old.candidate,previous)

    def test_real_worker_cli_refuses_disabled_access_without_network(self):
        env=dict(os.environ,FOLSOM_PROXY_INFERENCE_ENABLED='0')
        completed=subprocess.run([sys.executable,str(Path(candidate.__file__)),'_invoke'],input=json.dumps({'data':DATA,'profile':PROFILE}),capture_output=True,text=True,timeout=5,env=env)
        self.assertEqual(2,completed.returncode)
        actual=candidate.decode_worker(completed.stdout,completed.returncode,DATA,PROFILE)
        self.assertEqual('preflight',actual['diagnostics']['phase']);self.assertEqual('not_attempted',actual['diagnostics']['completion_delivery'])

    def test_unchanged_single_fact_messages_are_actually_dispatched(self):
        self.assertEqual(old_prompt.build_messages(DATA),candidate.build_messages(DATA))

    def test_actual_completion_uses_new_monthly_scope_rule(self):
        case=json.loads((ROOT/'contracts/clause-single-fact-contrasts-v12.json').read_text())['cases'][0]
        for fact in ('thirty-five (35) days','eighty (80) days'):
            reply=response();reply['choices'][0]['message']['content']=json.dumps({'decision':'relevant','evidence':case['input']['excerpt'],'fact':fact})
            emitted=[]
            with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request',side_effect=[{'data':[{'id':'test'}]},reply]):
                self.assertEqual(0,candidate.observe(case['input'],PROFILE,emitted.append))
            actual=candidate.decode_worker(encode(emitted),0,case['input'],PROFILE)
            self.assertEqual('completed',actual['outcome']);self.assertEqual(case['reference'],actual['result']['answer'])
            self.assertEqual('supported_explicit_monthly_scope',actual['result']['evidence_check']['status'])
            self.assertEqual(new_checker.PROCEDURE,actual['result']['evidence_check']['version'])

    def test_old_prompt_or_relabelled_old_trace_is_refused(self):
        value=old_prompt.validate_response(response(),DATA,PROFILE,1)
        with self.assertRaises(ValueError):candidate.validate_result(DATA,PROFILE,value)
        value['procedure_revision']='public-clause-single-fact-v13+explicit-monthly-scope-v1'
        with self.assertRaises(ValueError):candidate.validate_result(DATA,PROFILE,value)
        self.assertEqual(old.uncertain('invalid_worker_protocol'),candidate.decode_worker(encode(events(value)),0,DATA,PROFILE))

    def test_new_checker_trace_and_metadata_tampering_are_refused(self):
        value=result()
        for change in (lambda r:r['evidence_check'].update(status='forged'),lambda r:r.update(answer={'decision':'relevant'}),lambda r:r.update(extra='untrusted'),lambda r:r.update(procedure_revision=old_prompt.PROCEDURE)):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(ValueError):candidate.validate_result(DATA,PROFILE,bad)

    def test_invalid_response_is_bounded_validation_failure(self):
        reply=response();reply['choices'][0]['message']['content']='{}';emitted=[]
        with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request',side_effect=[{'data':[{'id':'test'}]},reply]):
            self.assertEqual(2,candidate.observe(DATA,PROFILE,emitted.append))
        actual=candidate.decode_worker(encode(emitted),2,DATA,PROFILE)
        self.assertEqual('validation',actual['diagnostics']['phase']);self.assertEqual('response_received',actual['diagnostics']['completion_delivery'])

    def test_json_type_changes_cannot_pass_as_exact_checker_trace(self):
        value=result()
        for change in (lambda r:r.update(authorizes_execution=0),
                       lambda r:r['evidence_check'].update(intervened=int(r['evidence_check']['intervened']))):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(ValueError):candidate.validate_result(DATA,PROFILE,bad)
