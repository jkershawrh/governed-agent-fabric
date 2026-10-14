import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import proxy_inference
import workload_pipeline
from industry_emulator import candidate_case
from test_local_benchmark import case, manifest

BASE = 'https://maas-rhdp.apps.maas.redhatworkshops.io/v1'


def profile():
    return {'id': 'cpu-8b-proxy', 'api_base': BASE, 'model': 'granite-3-2-8b-instruct-cpu',
            'system_fingerprint': 'vllm-0.23.0-417872cc', 'max_tokens': 64, 'timeout_seconds': 30}


def plan():
    result = manifest('ollama-local')
    w = result['workloads'][0]
    w['adapter'] = 'litellm-proxy'
    w['procedure_revision'] = 'public-cuad-fewshot-proxy-v1'
    w['candidates'][0]['profile'] = profile()
    return result


class ProxyBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.response = {'model': profile()['model'], 'system_fingerprint': profile()['system_fingerprint'],
                         'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'content': '{"relevant": true}'}}],
                         'usage': {'prompt_tokens': 347, 'completion_tokens': 6, 'total_tokens': 353}}

    def request(self, p, path, body=None):
        self.calls.append((path, body))
        if path == '/models':
            return {'data': [{'id': p['model']}]}
        return self.response

    def test_profiles_reject_urls_that_can_misroute_credentials(self):
        proxy_inference.validate_profile(profile())
        for url in ('http://example.com/v1', 'https://user:secret@example.com/v1', BASE+'?a=1', BASE+'#x', BASE+'/other', 'https://example.com:8443/v1'):
            with self.assertRaises(ValueError):
                proxy_inference.validate_profile({**profile(), 'api_base': url})

    def test_profiles_reject_secrets_and_unbounded_budgets(self):
        for key, value in [('api_key', 'not-a-real-key'), ('max_tokens', True), ('max_tokens', 99999),
                           ('timeout_seconds', 0), ('system_fingerprint', ''), ('model', '')]:
            with self.assertRaises(ValueError):
                proxy_inference.validate_profile({**profile(), key: value})

    def test_destination_binding_precedes_network_and_credential_use(self):
        with patch.dict(os.environ, {'FOLSOM_PROXY_API_BASE': 'https://different.example/v1'}, clear=True):
            with patch.object(proxy_inference.urllib.request, 'build_opener') as opener:
                with self.assertRaises(ValueError):
                    proxy_inference.request(profile(), '/models')
        opener.assert_not_called()

    def test_credential_file_requires_private_regular_file_and_never_enters_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            key = Path(directory)/'key'
            key.write_text('test-credential-only')
            key.chmod(0o600)
            with patch.dict(os.environ, {'FOLSOM_PROXY_API_BASE': BASE, 'FOLSOM_PROXY_KEY_FILE': str(key)}):
                self.assertEqual('test-credential-only', proxy_inference.credentials(profile()))
                key.chmod(0o644)
                with self.assertRaises(ValueError): proxy_inference.credentials(profile())
                key.chmod(0o600)
                link = Path(directory)/'link';link.symlink_to(key)
                with patch.dict(os.environ, {'FOLSOM_PROXY_KEY_FILE': str(link)}):
                    with self.assertRaises(ValueError): proxy_inference.credentials(profile())

    def test_reference_is_absent_and_observed_usage_is_preserved(self):
        c = case();c['reference']['secret'] = 'evaluation-only-marker'
        with patch.object(proxy_inference, 'request', side_effect=self.request):
            result = proxy_inference.complete(candidate_case(c), {'profile': profile()})
        self.assertNotIn('evaluation-only-marker', json.dumps(self.calls))
        self.assertEqual({'relevant': True}, result['answer'])
        self.assertEqual(353, result['usage']['total_tokens'])
        self.assertEqual(64, self.calls[-1][1]['max_tokens'])
        self.assertNotIn('num_ctx', self.calls[-1][1])
        self.assertFalse(result['authorizes_execution'])

    def test_identity_drift_and_incomplete_answers_are_refused(self):
        original = copy.deepcopy(self.response)
        for key in ('model', 'system_fingerprint'):
            self.response = {**original, key: 'changed'}
            with patch.object(proxy_inference, 'request', side_effect=self.request):
                with self.assertRaises(proxy_inference.ProxyIdentityChanged):
                    proxy_inference.complete(case(), {'profile': profile()})
        self.response = copy.deepcopy(original)
        self.response['choices'][0]['finish_reason'] = 'length'
        with patch.object(proxy_inference, 'request', side_effect=self.request):
            with self.assertRaises(ValueError):proxy_inference.complete(case(), {'profile': profile()})

    def test_missing_catalog_model_prevents_inference(self):
        with patch.object(proxy_inference, 'request', return_value={'data': []}) as request:
            with self.assertRaises(proxy_inference.ProxyIdentityChanged):
                proxy_inference.complete(case(), {'profile': profile()})
        self.assertEqual(1, request.call_count)


class ProxyPipelineTests(unittest.TestCase):
    def test_live_enablement_kind_and_procedure_are_bound(self):
        bundle = workload_pipeline.freeze(plan())
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'enablement'):workload_pipeline.run(bundle)
        changed = plan();changed['workloads'][0]['candidates'][0]['kind'] = 'deterministic'
        with self.assertRaises(ValueError):workload_pipeline.freeze(changed)
        changed = plan();changed['workloads'][0]['procedure_revision'] = 'wrong'
        with self.assertRaises(ValueError):workload_pipeline.freeze(changed)

    def test_pipeline_records_real_execution_mode_without_promoting(self):
        response = subprocess.CompletedProcess([], 0, json.dumps({'answer': {'relevant': True}, 'model_calls': 1}))
        with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '1'}):
            with patch.object(workload_pipeline.subprocess, 'run', return_value=response):
                result = workload_pipeline.run(workload_pipeline.freeze(plan()))
        self.assertEqual('live-proxy', result['trials'][0]['execution_mode'])
        self.assertEqual(1, result['model_calls_attempted'])
        self.assertEqual('GREEN', result['cells'][0]['gates']['quality'])
        self.assertEqual('AMBER', result['cells'][0]['gates']['generalization'])
        self.assertFalse(result['cells'][0]['eligible'])

    def test_identity_drift_stops_the_run_with_unrun_count(self):
        p = plan();p['workloads'][0]['budgets']['trials'] = 2
        error = subprocess.CalledProcessError(1, [], output=json.dumps({'adapter_error_type': 'ProxyIdentityChanged'}))
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'run'
            with patch.dict(os.environ, {'FOLSOM_PROXY_INFERENCE_ENABLED': '1'}):
                with patch.object(workload_pipeline.subprocess, 'run', side_effect=error) as worker:
                    with self.assertRaisesRegex(RuntimeError, 'identity'):
                        workload_pipeline.run(workload_pipeline.freeze(p), target)
            self.assertEqual(1, worker.call_count)
            self.assertEqual(1, json.loads((target/'execution-stop.json').read_text())['unrun_trials'])


if __name__ == '__main__':unittest.main()
