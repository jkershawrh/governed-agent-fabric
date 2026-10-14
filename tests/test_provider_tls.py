import unittest
from provider_tls_manifest import build
from model_manifest import IMAGE

class ProviderTLS(unittest.TestCase):
    def test_tls_keeps_owned_runtime_and_requires_secret_certificate(self):
        items=build()['items'];d=next(x for x in items if x['kind']=='Deployment');pod=d['spec']['template']['spec'];c=pod['containers'][0]
        self.assertIn('--no-async-scheduling',c['args']);self.assertIn('--enforce-eager',c['args']);self.assertEqual('1',c['args'][c['args'].index('--max-num-seqs')+1]);
        self.assertEqual(IMAGE,c['image']);self.assertIn('--ssl-keyfile',c['args']);self.assertIn('--ssl-certfile',c['args'])
        self.assertFalse(pod['automountServiceAccountToken'])
        self.assertEqual('HTTPS',c['readinessProbe']['httpGet']['scheme'])
        self.assertEqual('HTTPS',c['startupProbe']['httpGet']['scheme'])
        self.assertTrue(next(v for v in c['volumeMounts'] if v['name']=='provider-tls')['readOnly'])
        for x in items:self.assertEqual('folsom-agent-testbed',x['metadata']['namespace'])
        svc=next(x for x in items if x['kind']=='Service')
        self.assertTrue(any(v['port']==443 and v['targetPort']==8080 for v in svc['spec']['ports']))
        self.assertEqual('granite-provider-tls',svc['metadata']['annotations']['service.beta.openshift.io/serving-cert-secret-name'])
