import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import clause_combined_worker_v14 as candidate
import clause_combined_worker_v13 as old_worker
import clause_evidence_renewal_scope_v2 as new_checker
import clause_transport_observation_v1 as old
from test_clause_transport_observation_v1 import PROFILE,DATA,response,phases

ROOT=Path(candidate.__file__).parent
SENSITIVE='private-runtime-error-body'
CONFLICT=("This Agreement may be renewed for successive one (1) year terms by mutual written agreement of the parties. "
          "A party wishing to renew this Agreement shall give the other party notice thereof no less than thirty (30) days "
          "before the expiration of the term then in effect. In the event that either party does not give such notice, "
          "this Agreement shall be automatically renewed for another one (1) year.")

def result():return candidate.validate_response(response(),DATA,PROFILE,1.0)
def events(value):return phases(4)+[{'event':'result','result':value}]
def encode(rows):return ''.join(json.dumps(r)+'\n' for r in rows)

class CombinedWorkerTests(unittest.TestCase):
    def test_actual_request_matches_v13_messages_exactly(self):
        emitted=[]
        with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request',side_effect=[{'data':[{'id':'test'}]},response()]) as request:
            self.assertEqual(0,candidate.observe(DATA,PROFILE,emitted.append))
        body=request.call_args_list[1].args[2]
        self.assertEqual(old_worker.build_messages(DATA),body['messages'])
        self.assertEqual(candidate.build_messages(DATA),body['messages'])
        self.assertEqual((128,0,0,False),(body['max_tokens'],body['temperature'],body['seed'],body['stream']))
        self.assertEqual(candidate.checker.SCHEMA,body['response_format']['json_schema']['schema'])
        self.assertEqual(2,request.call_count)

    def test_governing_law_messages_are_unchanged(self):
        data={'category':'Governing Law','excerpt':'The agreement is governed by the laws of Texas.'}
        self.assertEqual(old_worker.build_messages(data),candidate.build_messages(data))

    def test_input_metadata_is_refused_before_catalog(self):
        for key in ('case_id','reference','prior_answer'):
            bad=dict(DATA,**{key:'must-not-cross-input-boundary'})
            with self.assertRaises(ValueError):candidate.build_messages(bad)
            emitted=[]
            with patch.dict(os.environ,{'FOLSOM_PROXY_INFERENCE_ENABLED':'1'}),patch.object(candidate.proxy,'request') as request:
                self.assertEqual(2,candidate.observe(bad,PROFILE,emitted.append))
            request.assert_not_called();self.assertEqual('not_attempted',emitted[-1]['diagnostics']['completion_delivery'])

    def test_successful_receipt_has_new_exact_procedure(self):
        value=result();self.assertEqual('public-clause-single-fact-v14+renewal-scope-v2',value['procedure_revision']);candidate.validate_result(DATA,PROFILE,value)
        self.assertFalse(value['authorizes_execution'])

    def test_old_receipt_cannot_be_admitted_as_new_procedure(self):
        value=old_worker.validate_response(response(),DATA,PROFILE,1.0)
        with self.assertRaises(ValueError):candidate.validate_result(DATA,PROFILE,value)

    def test_result_round_trip_retains_new_procedure(self):
        value=result();decoded=candidate.decode_worker(encode(events(value)),0,DATA,PROFILE)
        self.assertEqual('completed',decoded['outcome']);self.assertEqual(candidate.PROCEDURE,decoded['result']['procedure_revision']);self.assertEqual(value,decoded['result'])

    def test_parent_refuses_old_procedure_even_with_valid_events(self):
        value=old_worker.validate_response(response(),DATA,PROFILE,1.0)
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

    def test_renewal_scope_rules_reach_the_worker_checker(self):
        data={'category':'Notice Period To Terminate Renewal','excerpt':CONFLICT}
        raw={'decision':'relevant','evidence':CONFLICT[CONFLICT.index('A party'):CONFLICT.index(' In the event')],'fact':'thirty (30) days'}
        actual=candidate.checker.check(data,raw)
        self.assertEqual({'decision':'needs_review'},actual['answer'])
        self.assertGreaterEqual(len(actual['evidence_check']['conflict_spans']),2)
        continuation=("This Agreement shall continue for an initial two (2) years and shall continue thereafter until "
                      "terminated by either party upon thirty (30) days' prior written notice to the other party.")
        supported=candidate.checker.check({'category':'Notice Period To Terminate Renewal','excerpt':continuation},
            {'decision':'relevant','evidence':continuation,'fact':'thirty (30) days'})
        self.assertEqual({'decision':'relevant'},supported['answer'])
        self.assertEqual('supported_post_initial_continuation',supported['evidence_check']['status'])
        self.assertIs(candidate.checker,new_checker)

    def test_previous_module_behavior_is_not_mutated(self):
        before=old_worker.build_messages(DATA);procedure=old_worker.PROCEDURE
        candidate.build_messages(DATA);result()
        self.assertEqual(before,old_worker.build_messages(DATA));self.assertEqual(procedure,old_worker.PROCEDURE)
        self.assertIs(old_worker.checker,candidate.previous.checker);self.assertIs(old_worker,candidate.previous)

    def test_real_worker_cli_refuses_disabled_access_without_network(self):
        env=dict(os.environ,FOLSOM_PROXY_INFERENCE_ENABLED='0')
        completed=subprocess.run([sys.executable,str(Path(candidate.__file__)),'_invoke'],input=json.dumps({'data':DATA,'profile':PROFILE}),capture_output=True,text=True,timeout=5,env=env)
        self.assertEqual(2,completed.returncode)
        actual=candidate.decode_worker(completed.stdout,completed.returncode,DATA,PROFILE)
        self.assertEqual('preflight',actual['diagnostics']['phase']);self.assertEqual('not_attempted',actual['diagnostics']['completion_delivery'])
