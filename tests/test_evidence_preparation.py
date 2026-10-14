"""Tests use synthetic observations and exposed development cases, not holdout labels."""
import json
import unittest
from pathlib import Path
from evidence_preparation import prepare
from operational_triage_request_v3 import build_request

class PreparationTests(unittest.TestCase):
    def case(self, observations):
        return {'case_id':'synthetic','site':'test','evidence_time':'2026-10-14T00:00:00Z','task':'triage','observations':observations,'source_sha256':'a'*64}
    def test_expected_denials_and_authorized_failure_are_separate(self):
        p=prepare(self.case([{'id':'E1','fact_type':'request_statuses','value':{'missing_key':401,'wrong_key':403,'after_revocation':403,'completion:/v1/chat/completions':500}}]))
        f=p['facts'][0]['value']; self.assertEqual('matched',f[0]['expectation_result']); self.assertEqual('matched',f[1]['expectation_result']); self.assertEqual('matched',f[2]['expectation_result']); self.assertEqual('mismatched',f[3]['expectation_result'])
    def test_no_expected_role_for_unknown_request_name(self):
        f=prepare(self.case([{'id':'E1','fact_type':'request_statuses','value':{'custom':403}}]))['facts'][0]['value'][0]
        self.assertEqual('unknown',f['expectation_result'])
    def test_quota_arithmetic_and_exhausted_storage_preserved(self):
        q={'name':'q','namespace':'test','status':{'hard':{'requests.cpu':'1500m','requests.memory':'2Gi','requests.storage':'12Gi'},'used':{'requests.cpu':'500m','requests.memory':'1024Mi','requests.storage':'12Gi'}}}
        values=prepare(self.case([{'id':'E1','fact_type':'resourcequota_snapshot','value':[q]}]))['facts'][0]['value'][0]['resources']
        self.assertEqual('1',values['requests.cpu']['remaining']); self.assertEqual('1073741824',values['requests.memory']['remaining']); self.assertEqual('0',values['requests.storage']['remaining']); self.assertEqual('bytes',values['requests.storage']['unit'])
    def test_missing_or_unsupported_quota_is_unknown_not_zero(self):
        q={'status':{'hard':{'pods':'8','requests.memory':'not-a-quantity'},'used':{'requests.memory':'1Gi'}}}
        values=prepare(self.case([{'id':'E1','fact_type':'resourcequota_snapshot','value':[q]}]))['facts'][0]['value'][0]['resources']
        self.assertIsNone(values['pods']['remaining']); self.assertIsNone(values['requests.memory']['remaining'])
    def test_default_deny_and_additive_peer_conjunction_preserved(self):
        pol=[{'name':'deny','namespace':'test','spec':{'podSelector':{},'policyTypes':['Ingress','Egress']}},{'name':'allow','namespace':'test','spec':{'podSelector':{'matchLabels':{'app':'model'}},'policyTypes':['Ingress'],'ingress':[{'from':[{'namespaceSelector':{'matchLabels':{'name':'gateway'}},'podSelector':{'matchLabels':{'app':'gateway'}}}],'ports':[{'port':8080}]}]}}]
        f=prepare(self.case([{'id':'E1','fact_type':'networkpolicy_snapshot','value':pol}]))['facts'][0]['value']
        self.assertEqual([],f[0]['ingress']); self.assertEqual([],f[0]['egress']); self.assertEqual('AND',f[1]['ingress'][0]['peers'][0]['selector_operator']); self.assertEqual('TCP',f[1]['ingress'][0]['ports'][0]['protocol'])
    def test_peer_and_port_omission_means_unrestricted_not_denied(self):
        pol=[{'name':'allow','namespace':'test','spec':{'podSelector':{},'egress':[{}]}}]
        rule=prepare(self.case([{'id':'E1','fact_type':'networkpolicy_snapshot','value':pol}]))['facts'][0]['value'][0]['egress'][0]
        self.assertEqual('all destinations',rule['peer_scope']); self.assertEqual('all ports',rule['port_scope'])
    def test_missing_probe_cannot_become_failure(self):
        p=prepare(self.case([{'id':'E1','fact_type':'collection_scope','value':{'active_admission_or_packet_probe_performed':False}}]))
        self.assertIn('unmeasured',p['facts'][0]['value']['active_behavior']); self.assertNotIn('degraded',json.dumps(p))
    def test_unknown_fact_is_preserved_and_labels_not_consumed(self):
        c=self.case([{'id':'E1','fact_type':'new_type','value':{'opaque':'retain me'}}]); c['labels']='DO NOT SEND'
        p=prepare(c); self.assertEqual({'opaque':'retain me'},p['facts'][0]['value']); self.assertNotIn('DO NOT SEND',json.dumps(build_request(c,'test-model')))
    def test_duplicate_or_empty_evidence_ids_rejected(self):
        for obs in [[{'id':'','fact_type':'x','value':1}],[{'id':'E1','fact_type':'x','value':1},{'id':'E1','fact_type':'y','value':2}]]:
            with self.assertRaises(ValueError): prepare(self.case(obs))
    def test_request_no_tools_no_mutation_and_new_frozen_budget(self):
        r=build_request(self.case([{'id':'E1','fact_type':'x','value':1}]),'test-model'); self.assertNotIn('tools',r); self.assertEqual(640,r['max_tokens']); self.assertEqual(0,r['temperature']); self.assertEqual('json_schema',r['response_format']['type'])
    def test_actual_exposed_cases_keep_every_source_id(self):
        cases=json.loads(Path('contracts/operational-heldout-cases-v2.json').read_text())['corpus']['cases']
        for c in cases:
            if c['case_id'] in ['C06','C08','C13','C14']:
                self.assertEqual([o['id'] for o in c['observations']],[f['evidence_id'] for f in prepare(c)['facts']])
