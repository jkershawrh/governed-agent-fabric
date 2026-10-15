import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import clause_transport_observation_v1 as observer
import clause_context_experiment_v9 as candidate

PROFILE = {'id': 'test', 'api_base': 'https://example.test/v1', 'model': 'test',
           'system_fingerprint': 'test-fp', 'max_tokens': 128, 'timeout_seconds': 30}
DATA = {'category': 'Notice Period To Terminate Renewal',
        'excerpt': 'This agreement remains effective until either party terminates it on twenty days written notice.'}
PHASES = ['preflight', 'catalog', 'completion', 'validation']
SECRET = 'sk-PRIVATE-MUST-NOT-BE-RETAINED'


def response():
    return {'model': 'test', 'system_fingerprint': 'test-fp',
            'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'content': json.dumps(
                {'decision': 'irrelevant', 'evidence': None, 'fact': None})}}],
            'usage': {'prompt_tokens': 200, 'completion_tokens': 30, 'total_tokens': 230}}


def phases(count):
    return [{'event': 'phase', 'phase': p} for p in PHASES[:count]]


def failure(phase, category='timeout', status=None):
    delivery = {'preflight':'not_attempted','catalog':'not_attempted',
                'completion':'indeterminate','validation':'response_received'}[phase]
    return {'event':'failure','diagnostics':{'phase':phase,'category':category,
            'http_status':status,'completion_delivery':delivery}}


def observe(effects, data=DATA, enabled='1'):
    events=[]
    with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED':enabled}), \
         patch.object(candidate.proxy,'request',side_effect=effects) as request:
        status=observer.observe(data,PROFILE,'treatment',events.append)
    return status,events,request


def parent(events, status=2, error=None):
    output=''.join(json.dumps(e)+'\n' for e in events)
    value=subprocess.CompletedProcess(['worker'],status,stdout=output,stderr=SECRET)
    with patch.object(subprocess,'run',side_effect=error,return_value=value) as worker:
        result=observer.run_worker(DATA,PROFILE,'treatment')
    return result,worker


class TransportObservationTests(unittest.TestCase):
    def test_catalog_timeout_is_distinct_from_a_completion_attempt(self):
        status,events,request=observe([TimeoutError(SECRET)])
        self.assertEqual(2,status);self.assertEqual(1,request.call_count)
        self.assertEqual(phases(2)+[failure('catalog')],events)
        self.assertNotIn(SECRET,json.dumps(events))

    def test_completion_timeout_preserves_indeterminate_delivery(self):
        status,events,request=observe([{'data':[{'id':'test'}]},TimeoutError(SECRET)])
        self.assertEqual(2,status);self.assertEqual(2,request.call_count)
        self.assertEqual(phases(3)+[failure('completion')],events)

    def test_http_status_is_allowlisted_without_exception_text(self):
        status,events,_=observe([ValueError('Proxy HTTP status 503')])
        self.assertEqual(phases(2)+[failure('catalog','http_status',503)],events)
        for error in (ValueError('Proxy HTTP status 503 '+SECRET),RuntimeError(SECRET)):
            status,events,_=observe([error])
            self.assertEqual(phases(2)+[failure('catalog','worker_error')],events)
            self.assertNotIn(SECRET,json.dumps(events))

    def test_success_uses_unchanged_prompt_and_verifier(self):
        status,events,request=observe([{'data':[{'id':'test'}]},response()])
        self.assertEqual(0,status)
        self.assertEqual(phases(4),events[:-1])
        self.assertEqual('result',events[-1]['event'])
        candidate.validate_result(DATA,PROFILE,'treatment',events[-1]['result'])
        payload=request.call_args_list[1].args[2]
        self.assertEqual(candidate.build_messages(DATA,'treatment'),payload['messages'])
        self.assertEqual((128,0,0,False),(payload['max_tokens'],payload['temperature'],payload['seed'],payload['stream']))
        self.assertEqual(2,request.call_count)

    def test_invalid_response_retains_received_state_without_body(self):
        value=response();value['choices'][0]['message']['content']=SECRET
        status,events,_=observe([{'data':[{'id':'test'}]},value])
        self.assertEqual(2,status)
        self.assertEqual(phases(4)+[failure('validation','response_validation')],events)
        self.assertNotIn(SECRET,json.dumps(events))

    def test_references_and_disabled_access_fail_before_network(self):
        for data,enabled in ((dict(DATA,reference={'decision':'irrelevant'}),'1'),(DATA,'0')):
            status,events,request=observe([],data,enabled)
            self.assertEqual(2,status);request.assert_not_called()
            self.assertEqual(phases(1)+[failure('preflight','worker_error')],events)

    def test_parent_retains_safe_diagnostics_for_nonzero_worker_exit(self):
        result,worker=parent(phases(3)+[failure('completion')])
        self.assertEqual('adapter_failure',result['outcome'])
        self.assertEqual(failure('completion')['diagnostics'],result.get('diagnostics'))
        self.assertIsNone(result['result']);self.assertNotIn(SECRET,json.dumps(result))
        self.assertEqual(1,worker.call_count)
        self.assertEqual(40,worker.call_args.kwargs['timeout'])
        self.assertEqual({'data','profile','arm'},set(json.loads(worker.call_args.kwargs['input'])))

    def test_parent_success_is_revalidated_and_excludes_worker_stderr(self):
        _,events,_=observe([{'data':[{'id':'test'}]},response()])
        result,_=parent(events,0)
        self.assertEqual('completed',result['outcome'])
        self.assertIsNone(result.get('diagnostics'))
        candidate.validate_result(DATA,PROFILE,'treatment',result['result'])
        self.assertNotIn(SECRET,json.dumps(result))

    def test_parent_deadline_never_asserts_no_dispatch_from_a_prefix(self):
        for count in (0,2,3,4):
            partial=''.join(json.dumps(e)+'\n' for e in phases(count)).encode()
            error=subprocess.TimeoutExpired('worker',40,output=partial,stderr=SECRET.encode())
            result,worker=parent([],error=error)
            self.assertEqual('deadline_exceeded',result['outcome'])
            self.assertEqual({'phase':PHASES[count-1] if count else 'unknown','category':'worker_deadline',
                              'http_status':None,'completion_delivery':'indeterminate'},result.get('diagnostics'))
            self.assertEqual(1,worker.call_count);self.assertNotIn(SECRET,json.dumps(result))

    def test_parent_rejects_malformed_or_inconsistent_receipts(self):
        valid=phases(3)+[failure('completion')]
        variants=[[],valid[:-1],valid+[valid[-1]],list(reversed(valid)),
                  [{'event':'phase','phase':'catalog'},failure('catalog')]]
        for field,value in [('phase','catalog'),('category',SECRET),('http_status',True),
                            ('completion_delivery','not_attempted'),('secret',SECRET)]:
            edited=copy.deepcopy(valid);edited[-1]['diagnostics'][field]=value;variants.append(edited)
        for events in variants:
            result,_=parent(events)
            self.assertEqual('adapter_failure',result['outcome'])
            self.assertEqual({'phase':'unknown','category':'invalid_worker_protocol','http_status':None,
                              'completion_delivery':'indeterminate'},result.get('diagnostics'))
            self.assertNotIn(SECRET,json.dumps(result))
        result,_=parent(valid,0)
        self.assertEqual('invalid_worker_protocol',result.get('diagnostics',{}).get('category'))

    def test_worker_launch_error_and_untrusted_output_do_not_leak(self):
        result,worker=parent([],error=OSError(SECRET))
        self.assertEqual('worker_launch_error',result.get('diagnostics',{}).get('category'))
        self.assertNotIn(SECRET,json.dumps(result));self.assertEqual(1,worker.call_count)
        for output in (SECRET,'x'*70000,b'\xff'):
            value=subprocess.CompletedProcess(['worker'],2,stdout=output,stderr=SECRET)
            with patch.object(subprocess,'run',return_value=value): result=observer.run_worker(DATA,PROFILE,'treatment')
            self.assertEqual('invalid_worker_protocol',result.get('diagnostics',{}).get('category'))
            self.assertNotIn(SECRET,json.dumps(result))

    def test_transport_and_malformed_json_categories_are_bounded(self):
        errors=[(ValueError('Proxy transport failed'),'transport_failure'),
                (json.JSONDecodeError(SECRET,SECRET,0),'invalid_json')]
        for error,category in errors:
            status,events,_=observe([{'data':[{'id':'test'}]},error])
            self.assertEqual(2,status)
            self.assertEqual(phases(3)+[failure('completion',category)],events)
            self.assertNotIn(SECRET,json.dumps(events))

    def test_success_receipt_cannot_replace_identity_trace_or_usage(self):
        _,events,_=observe([{'data':[{'id':'test'}]},response()])
        for change in ('identity','trace','usage','extra'):
            altered=copy.deepcopy(events);result=altered[-1]['result']
            if change=='identity':result['reported_model']='other'
            elif change=='trace':result['evidence_check']['status']='fabricated'
            elif change=='usage':result['usage']['total_tokens']=231
            else:result['private']=SECRET
            outcome,_=parent(altered,0)
            self.assertEqual('invalid_worker_protocol',outcome.get('diagnostics',{}).get('category'))
            self.assertNotIn(SECRET,json.dumps(outcome))

    def test_actual_worker_rejects_extra_input_without_network(self):
        command=[sys.executable,str(Path(observer.__file__)),'_invoke']
        result=subprocess.run(command,input=json.dumps({'data':DATA,'profile':PROFILE,'arm':'treatment',
                              'reference':{'decision':'irrelevant'}}),capture_output=True,text=True,timeout=5)
        self.assertEqual(2,result.returncode)
        self.assertEqual(phases(1)+[failure('preflight','invalid_input')],
                         [json.loads(line) for line in result.stdout.splitlines()])
        self.assertEqual('',result.stderr)


if __name__=='__main__':unittest.main()
