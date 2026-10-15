import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import clause_evidence_alignment as v5
import clause_evidence_relations as checker
import clause_live_v6 as live
import clause_requirements as requirements
import proxy_inference
import workload_pipeline as pipeline
from industry_emulator import candidate_case


class LiveRelationshipAdapterTests(unittest.TestCase):
    def setUp(self):
        self.profile = {'id': 'unit-test', 'api_base': 'https://example.test/v1',
                        'model': 'test', 'system_fingerprint': 'fp',
                        'max_tokens': 128, 'timeout_seconds': 30}
        self.case = requirements.load_authored()[1]

    def response(self, raw):
        return {'model': 'test', 'system_fingerprint': 'fp',
                'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'content': json.dumps(raw)}}],
                'usage': {'prompt_tokens': 100, 'completion_tokens': 50, 'total_tokens': 150}}

    def invoke(self, data, response):
        with patch.object(proxy_inference, 'request', side_effect=[{'data': [{'id': 'test'}]}, response]) as request:
            result = pipeline.invoke(live.ADAPTER, {'input': data}, {'profile': self.profile})
        return result, request.call_args_list

    def test_source_procedure_budget_and_enablement_are_bound(self):
        plan = live.plan_for(self.case, self.profile)
        bundle = pipeline.freeze(plan)
        for name in ('clause_live_v6.py', 'clause_evidence_relations.py'):
            self.assertIn(name, bundle['source_sha256_by_file'])
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'enablement'):
                pipeline.run(bundle)
        changed = copy.deepcopy(plan)
        changed['workloads'][1]['procedure_revision'] = v5.PROCEDURE
        with self.assertRaises(ValueError): pipeline.freeze(changed)
        for key, value in [('max_tokens', 129), ('max_tokens', True), ('timeout_seconds', 31)]:
            with self.assertRaises(ValueError): live.plan_for(self.case, {**self.profile, key: value})

    def test_transport_keeps_prompt_and_recovery_trace_without_references(self):
        data = {'category': 'Notice Period To Terminate Renewal',
                'excerpt': 'This agreement renews unless a party gives notice thirty days before expiry. Either party may terminate at any time with 180 days written notice.'}
        raw = {'decision': 'relevant', 'evidence': 'Either party may terminate at any time with 180 days written notice.', 'fact': '180 days'}
        got, calls = self.invoke(data, self.response(raw))
        self.assertEqual({'decision': 'relevant'}, got['answer'])
        self.assertEqual('supported_source_recovery', got['evidence_check']['status'])
        self.assertEqual('thirty days', got['evidence_check']['fact_span']['text'])
        self.assertEqual(raw, got['model_evidence'])
        self.assertEqual(checker.check(data, raw)['evidence_check'], got['evidence_check'])
        body = calls[1].args[2]
        self.assertEqual(checker.build_messages(data), body['messages'])
        self.assertEqual(checker.SCHEMA, body['response_format']['json_schema']['schema'])
        self.assertEqual(128, body['max_tokens'])
        self.assertEqual(0, body['temperature'])
        self.assertEqual(0, body['seed'])
        self.assertFalse(got['authorizes_execution'])
        self.assertEqual(2, len(calls))
        actor = candidate_case({**self.case, 'reference': {'private_test_marker': 'never-send'}})
        self.assertNotIn('never-send', json.dumps(actor))

    def test_direct_plan_mutation_cannot_bypass_adapter_budgets(self):
        plan = live.plan_for(self.case, self.profile)
        for field, value in [('max_tokens', 129), ('timeout_seconds', 31)]:
            changed = copy.deepcopy(plan)
            changed['workloads'][1]['candidates'][0]['profile'][field] = value
            with self.assertRaises(ValueError): pipeline.freeze(changed)
        for field, value in [('deadline_seconds', 41), ('trials', 2)]:
            changed = copy.deepcopy(plan)
            changed['workloads'][1]['budgets'][field] = value
            with self.assertRaises(ValueError): pipeline.freeze(changed)

    def test_unsupported_source_is_review_not_completion_or_fabricated_evidence(self):
        data = {'category': 'Governing Law', 'excerpt': 'The laws of Texas shall not govern this agreement.'}
        raw = {'decision': 'relevant', 'evidence': data['excerpt'], 'fact': 'Texas'}
        got, _ = self.invoke(data, self.response(raw))
        self.assertEqual({'decision': 'needs_review'}, got['answer'])
        self.assertEqual({'decision': 'relevant'}, got['raw_model_answer'])
        self.assertEqual(raw, got['model_evidence'])

    def test_identity_truncation_and_usage_fail_without_retry(self):
        data = self.case['input']
        raw = {'decision': 'needs_review', 'evidence': None, 'fact': None}
        responses = []
        response = self.response(raw); response['model'] = 'changed'; responses.append(response)
        response = self.response(raw); response['choices'][0]['finish_reason'] = 'length'; responses.append(response)
        for usage in ({'prompt_tokens': 100, 'completion_tokens': True, 'total_tokens': 101},
                      {'prompt_tokens': 100, 'completion_tokens': 129, 'total_tokens': 229},
                      {'prompt_tokens': 100, 'completion_tokens': 50, 'total_tokens': 151},
                      {'prompt_tokens': 4096, 'completion_tokens': 1, 'total_tokens': 4097}, {}):
            response = self.response(raw); response['usage'] = usage; responses.append(response)
        for response in responses:
            with patch.object(proxy_inference, 'request', side_effect=[{'data': [{'id': 'test'}]}, response]) as request:
                with self.assertRaises(ValueError):
                    pipeline.invoke(live.ADAPTER, {'input': data}, {'profile': self.profile})
            self.assertEqual(2, request.call_count)
        with patch.object(proxy_inference, 'request', return_value={'data': []}) as request:
            with self.assertRaises(proxy_inference.ProxyIdentityChanged):
                pipeline.invoke(live.ADAPTER, {'input': data}, {'profile': self.profile})
        self.assertEqual(1, request.call_count)

    def test_worker_timeout_is_retained_and_not_retried(self):
        plan = live.plan_for(self.case, self.profile)
        plan['workloads'] = [plan['workloads'][1]]
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'run'
            with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '1'}):
                with patch.object(pipeline.subprocess, 'run', side_effect=subprocess.TimeoutExpired('worker', 40)) as worker:
                    report = pipeline.run(pipeline.freeze(plan), target)
            self.assertEqual(1, worker.call_count)
            self.assertEqual(40, worker.call_args.kwargs['timeout'])
            row = report['trials'][0]
            self.assertEqual('deadline_exceeded', row['outcome'])
            self.assertEqual(1, row['model_calls_attempted'])
            self.assertEqual('live-proxy', row['execution_mode'])
            self.assertEqual(0, row['automatic_retries'])
            self.assertNotIn('output', row)
            self.assertEqual(row, json.loads((target/'trials.jsonl').read_text()))


if __name__ == '__main__': unittest.main()
