import unittest
from maas_access_manifest import build

class MaaSAccessContract(unittest.TestCase):
    def test_access_is_one_identity_and_one_owned_provider(self):
        items=build()['items']
        for x in items:
            self.assertEqual('models-as-a-service' if x['kind'] in ('MaaSAuthPolicy','MaaSSubscription') else 'folsom-agent-testbed',x['metadata']['namespace'])
            self.assertNotEqual('ClusterRoleBinding',x['kind'])
        auth=next(x for x in items if x['kind']=='MaaSAuthPolicy')
        self.assertEqual([],auth['spec']['subjects']['groups'])
        self.assertEqual(['system:serviceaccount:folsom-agent-testbed:maas-access-client'],auth['spec']['subjects']['users'])
        subscription=next(x for x in items if x['kind']=='MaaSSubscription')
        self.assertEqual(1,len(subscription['spec']['modelRefs']))
        self.assertEqual(128,subscription['spec']['modelRefs'][0]['tokenRateLimits'][0]['limit'])
        self.assertNotIn('api-key',str(items))

    def test_gateway_provider_ingress_does_not_allow_other_namespaces(self):
        policy=next(x for x in build()['items'] if x['kind']=='NetworkPolicy')
        src=policy['spec']['ingress'][0]['from'][0]
        self.assertEqual('openshift-ingress',src['namespaceSelector']['matchLabels']['kubernetes.io/metadata.name'])
        self.assertEqual('maas-default-gateway',src['podSelector']['matchLabels']['gateway.networking.k8s.io/gateway-name'])
        self.assertEqual([{'protocol':'TCP','port':8080}],policy['spec']['ingress'][0]['ports'])
