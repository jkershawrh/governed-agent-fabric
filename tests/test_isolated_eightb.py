import unittest
from isolated_eightb import build_manifest,build_access_manifest,NAMESPACE,MODEL_REPO,MODEL_REVISION

class IsolatedEightBTests(unittest.TestCase):
    def test_no_excluded_namespace_or_secret_payload(self):
        import json
        m=build_manifest();s=json.dumps(m);self.assertNotIn('rhoai-learning',s);self.assertNotIn('stringData',s);self.assertNotIn('kind": "Secret',s)
    def test_namespace_storage_and_resource_bounds(self):
        items=build_manifest()['items'];pvc=next(i for i in items if i['kind']=='PersistentVolumeClaim');self.assertEqual(NAMESPACE,pvc['metadata']['namespace']);self.assertEqual('nfs-storage',pvc['spec']['storageClassName']);self.assertEqual('20Gi',pvc['spec']['resources']['requests']['storage'])
        dep=next(i for i in items if i['kind']=='Deployment');c=dep['spec']['template']['spec']['containers'][0];self.assertEqual('8',c['resources']['requests']['cpu']);self.assertEqual('32Gi',c['resources']['limits']['memory']);self.assertTrue(c['volumeMounts'][0]['readOnly'])
    def test_fetch_is_pinned_and_hash_qualified(self):
        cm=next(i for i in build_manifest()['items'] if i['kind']=='ConfigMap');s=cm['data']['fetch.py'];self.assertIn(MODEL_REPO,s);self.assertIn(MODEL_REVISION,s);self.assertIn('sha256',s);self.assertIn('file mismatch',s)
    def test_no_public_route_or_ingress_and_scoped_gateway_path(self):
        items=build_manifest()['items'];self.assertFalse(any(i['kind'] in ('Route','Ingress') for i in items));p=next(i for i in items if i['kind']=='NetworkPolicy' and i['metadata']['name']=='provider-ingress');peer=p['spec']['ingress'][0]['from'][0];self.assertIn('namespaceSelector',peer);self.assertIn('podSelector',peer)
    def test_serving_never_uses_public_fetch_egress_label(self):
        d=next(i for i in build_manifest()['items'] if i['kind']=='Deployment');self.assertEqual('model-provider',d['spec']['template']['metadata']['labels']['role']);self.assertEqual('Recreate',d['spec']['strategy']['type'])
    def test_new_access_is_exact_owner_and_new_subscription(self):
        items=build_access_manifest()['items'];model=items[0];self.assertIn(NAMESPACE,model['spec']['endpoint']);self.assertEqual('gaf-granite8b-upstream',model['spec']['credentialRef']['name'])
        sub=items[-1];self.assertEqual('folsom-granite8b-pilot',sub['metadata']['name']);self.assertEqual([],sub['spec']['owner']['groups']);self.assertEqual(['system:serviceaccount:folsom-agent-testbed:maas-access-client'],sub['spec']['owner']['users'])
    def test_fetch_overrides_inherited_offline_mode(self):
        j=next(i for i in build_manifest()['items'] if i['kind']=='Job');e={x['name']:x.get('value') for x in j['spec']['template']['spec']['containers'][0]['env']};self.assertEqual('0',e.get('HF_HUB_OFFLINE'));self.assertEqual('0',e.get('TRANSFORMERS_OFFLINE'))

    def test_upstream_credential_contract_is_watchable(self):
        from isolated_eightb import credential_contract
        c=credential_contract()['upstream'];self.assertEqual('api-key',c['data_field']);self.assertEqual('true',c['labels']['inference.llm-d.ai/ipp-managed']);self.assertEqual('folsom-agent-testbed',c['namespace'])
        self.assertEqual('key',credential_contract()['serving']['data_field'])
