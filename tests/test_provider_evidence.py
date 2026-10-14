import unittest
from observe_provider import provider_identity_checks, pair_checks

PIN = 'registry.redhat.io/rhaii/vllm-cpu-rhel9@sha256:' + 'a' * 64

class ProviderEvidence(unittest.TestCase):
    def test_observed_runtime_must_match_exact_pin_and_be_ready(self):
        pods = [{'images': [{'name': 'model-server', 'image_id': PIN, 'ready': True}]}]
        self.assertTrue(all(provider_identity_checks(pods, PIN).values()))
        pods[0]['images'][0]['image_id'] = PIN[:-1] + 'b'
        self.assertFalse(provider_identity_checks(pods, PIN)['runtime_digest_matched'])
        pods[0]['images'][0]['ready'] = False
        self.assertFalse(provider_identity_checks(pods, PIN)['provider_ready'])
        self.assertFalse(any(provider_identity_checks([], PIN).values()))

    def test_pair_requires_full_artifact_and_observed_identity(self):
        a = {'state': 'observed', 'checks': {'provider_ready': True, 'runtime_digest_matched': True, 'artifact_manifest_bound': True}, 'model_manifest': {'artifact_sha256': 'a' * 64}}
        b = {**a, 'model_manifest': {'artifact_sha256': 'b' * 64}}
        self.assertFalse(pair_checks(a, b)['same_model_artifact'])
        b['model_manifest'] = a['model_manifest']
        self.assertTrue(all(pair_checks(a, b).values()))
        b = {**b, 'state': 'not_observed'}
        self.assertFalse(pair_checks(a, b)['both_observed'])
