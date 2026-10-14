import unittest
from eight_b_manifest import build_manifest
class EightBManifestTests(unittest.TestCase):
    def test_reuses_existing_provider_without_changing_runtime(self):
        items=build_manifest()['items'];self.assertFalse(any(x['kind'] in ('Deployment','InferenceService','Secret','NetworkPolicy') for x in items))
        model=next(x for x in items if x['kind']=='ExternalModel')
        self.assertEqual(model['spec']['endpoint'],'llama31-8b-w8a8-predictor.rhoai-learning.svc.cluster.local')
        self.assertEqual(model['metadata']['annotations']['maas.opendatahub.io/port'],'80')
    def test_new_alias_and_subscription_leave_old_candidate_intact(self):
        items=build_manifest()['items'];self.assertFalse(any(x['metadata']['name']=='folsom-granite' for x in items))
        subscription=next(x for x in items if x['kind']=='MaaSSubscription')
        self.assertEqual(subscription['metadata']['name'],'folsom-8b-pilot')
        self.assertEqual(subscription['spec']['modelRefs'][0]['name'],'folsom-llama8b')
    def test_auth_is_bound_to_testbed_client_only(self):
        policy=next(x for x in build_manifest()['items'] if x['kind']=='MaaSAuthPolicy')
        self.assertEqual(policy['spec']['subjects']['users'],['system:serviceaccount:folsom-agent-testbed:maas-access-client'])
        self.assertEqual(policy['spec']['subjects']['groups'],[])
    def test_bounded_subscription_and_no_public_route(self):
        items=build_manifest()['items'];self.assertFalse(any(x['kind'] in ('Route','Gateway','RoleBinding','ClusterRoleBinding') for x in items))
        subscription=next(x for x in items if x['kind']=='MaaSSubscription')
        self.assertEqual(subscription['spec']['modelRefs'][0]['tokenRateLimits'],[{'limit':2048,'window':'1m'}])

class IsolatedEightBManifestTests(unittest.TestCase):
    def setUp(self):
        import json
        from pathlib import Path
        self.items=json.loads(Path('deploy/oberon-eight-b-isolated-runtime.json').read_text())['items']
    def test_replica_is_bounded_and_does_not_autoselect_for_other_models(self):
        runtime=next(x for x in self.items if x['kind']=='ServingRuntime')
        self.assertFalse(runtime['spec']['supportedModelFormats'][0]['autoSelect'])
        container=runtime['spec']['containers'][0]
        self.assertEqual(container['resources']['limits'],{'cpu':'8','memory':'24Gi'})
        self.assertIn('--max-num-seqs=1',container['args']);self.assertIn('--max-model-len=2048',container['args'])
        inference=next(x for x in self.items if x['kind']=='InferenceService')
        self.assertFalse(inference['spec']['predictor']['automountServiceAccountToken'])
        self.assertEqual(inference['spec']['predictor']['maxReplicas'],1)
    def test_provider_requires_upstream_key_and_gateway_only_ingress(self):
        runtime=next(x for x in self.items if x['kind']=='ServingRuntime')
        self.assertIn('--api-key=$(FOLSOM_8B_UPSTREAM_KEY)',runtime['spec']['containers'][0]['args'])
        policy=next(x for x in self.items if x['kind']=='NetworkPolicy')
        peer=policy['spec']['ingress'][0]['from'][0]
        self.assertEqual(peer['namespaceSelector']['matchLabels']['kubernetes.io/metadata.name'],'openshift-ingress')
        self.assertEqual(peer['podSelector']['matchLabels']['gateway.networking.k8s.io/gateway-name'],'maas-default-gateway')
    def test_old_shared_model_is_not_a_mutation_target(self):
        self.assertFalse(any(x['metadata']['name'] in ('llama31-8b-w8a8','vllm-cpu-x86') for x in self.items))
        inference=next(x for x in self.items if x['kind']=='InferenceService')
        self.assertEqual(inference['spec']['predictor']['model']['storageUri'],'pvc://model-store/llama31-8b-w8a8')
