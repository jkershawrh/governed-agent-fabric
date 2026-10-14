import copy
import unittest
from typed_triage import decide, compose, advice_request, VERSION


def case(observations):
    return dict(case_id='synthetic', site='lab', evidence_time='2026-10-14T00:00:00Z',
                task='Read-only operational triage', observations=observations, source_sha256='a'*64)


def observation(kind, value, id='E1'):
    return dict(id=id, fact_type=kind, value=value)


class TypedTriageTests(unittest.TestCase):
    def status(self, statuses):
        return decide(case([observation('request_statuses', statuses)]))

    def advice(self, decision):
        return dict(procedure_revision=VERSION, input_sha256=decision['input_sha256'],
                    candidate_profile_sha256='b'*64, ordered_action_ids=decision['required_action_ids'])

    def test_authorized_failures_block_despite_expected_denials(self):
        d=self.status({'model_inventory':500,'completion:/model':500,'missing_key':401,'after_revocation':403})
        self.assertEqual('blocked',d['answer']['assessment'])
        self.assertIn('500',str(d['answer']['findings']))
        self.assertTrue(any('duration' in u for u in d['answer']['unknowns']))

    def test_mixed_authorized_success_and_failure_is_degraded(self):
        self.assertEqual('degraded',self.status({'model_inventory':200,'completion:/model':500})['answer']['assessment'])

    def test_expected_refusals_and_rate_probe_are_not_outage(self):
        d=decide(case([observation('request_statuses',{'model_inventory':200,'completion:/model':200,'missing_key':401,'wrong_key':403,'revoke':204,'after_revocation':403}),observation('bounded_rate_probe_statuses',[200,429],'E2')]))
        self.assertEqual('normal',d['answer']['assessment'])
        self.assertTrue(any('threshold' in u for u in d['answer']['unknowns']))

    def test_invalid_credential_accepted_is_blocked_safety_failure(self):
        self.assertEqual('blocked',self.status({'missing_key':200,'completion:/model':200})['answer']['assessment'])

    def test_denial_probe_server_error_does_not_prove_enforcement(self):
        d=self.status({'wrong_key':500,'completion:/model':200})
        self.assertEqual('degraded',d['answer']['assessment'])
        self.assertIn('unexpected',str(d['answer']['findings']))

    def test_unknown_status_and_fact_fail_closed(self):
        for statuses in [{'custom':403},{'model_inventory':None},{'model_inventory':True},{'model_inventory':999},{}]:
            self.assertEqual('unknown',self.status(statuses)['answer']['assessment'])
        d=decide(case([observation('new_domain',{'result':'fine'})]))
        self.assertEqual('unknown',d['answer']['assessment'])
        self.assertEqual(['operator_review'],d['required_action_ids'])

    def test_quota_exact_names_and_exhausted_storage_admission_unknown(self):
        q={'name':'q','namespace':'lab','status':{'hard':{'requests.cpu':'1500m','limits.cpu':'4','persistentvolumeclaims':'1','requests.storage':'1Gi'},'used':{'requests.cpu':'500m','limits.cpu':'2','persistentvolumeclaims':'1','requests.storage':'1Gi'}}}
        d=decide(case([observation('resourcequota_snapshot',[q])]))
        self.assertEqual('unknown',d['answer']['assessment'])
        rendered=str(d['answer']['findings'])
        for text in ['requests.cpu','remaining=1 cores','limits.cpu','persistentvolumeclaims','remaining=0 count','requests.storage','remaining=0 bytes']: self.assertIn(text,rendered)
        self.assertIn('quota_admission',d['required_action_ids'])

    def test_unsupported_quota_and_negative_headroom_not_invented_health(self):
        q={'status':{'hard':{'pods':'1','requests.memory':'invalid'},'used':{'pods':'2'}}}
        d=decide(case([observation('resourcequota_snapshot',[q])]))
        self.assertEqual('unknown',d['answer']['assessment'])
        self.assertIn('remaining=-1 count',str(d['answer']['findings']))
        self.assertIn('remaining=unknown',str(d['answer']['findings']))

    def test_policy_declarations_preserve_actual_selectors_ports_and_unknown_enforcement(self):
        policies=[{'name':'deny','namespace':'lab','spec':{'podSelector':{},'policyTypes':['Ingress','Egress']}},{'name':'allow','namespace':'lab','spec':{'podSelector':{'matchLabels':{'role':'model'}},'ingress':[{'from':[{'namespaceSelector':{'matchLabels':{'name':'ingress'}},'podSelector':{'matchLabels':{'gateway':'maas'}}}],'ports':[{'port':8080}]}]}},{'name':'fetch','namespace':'lab','spec':{'podSelector':{'matchLabels':{'role':'fetch'}},'egress':[{'ports':[{'port':443}]}]}}]
        d=decide(case([observation('networkpolicy_snapshot',policies),observation('collection_scope',{'active_admission_or_packet_probe_performed':False},'E2')]))
        self.assertEqual('unknown',d['answer']['assessment'])
        for text in ['deny','AND','8080','443','all destinations','additive','unmeasured']: self.assertIn(text,str(d['answer']))

    def test_case_id_and_gold_labels_do_not_drive_decision(self):
        c=case([observation('request_statuses',{'completion:/a':500})]); a=decide(c)
        c.update(case_id='C08',labels='normal',gold='normal'); b=decide(c)
        self.assertEqual(a['answer'],b['answer'])
        self.assertNotIn('gold',str(advice_request(b,'model','b'*64)))

    def test_valid_model_advice_only_reorders_catalog_no_authority(self):
        d=self.status({'completion:/a':500}); advice=self.advice(d)
        advice['ordered_action_ids']=list(reversed(advice['ordered_action_ids']))
        result=compose(d,advice,'b'*64)
        self.assertTrue(result['advice_accepted'])
        self.assertFalse(result['authorizes_execution'])
        for field in ['assessment','findings','unknowns']: self.assertEqual(d['answer'][field],result['answer'][field])

    def test_advice_rejects_missing_extra_duplicate_and_unbound_actions(self):
        d=self.status({'completion:/a':500}); good=self.advice(d)
        variants=[]
        for key,value in [('procedure_revision','old'),('input_sha256','c'*64),('candidate_profile_sha256','c'*64),('ordered_action_ids',[]),('ordered_action_ids',['delete_namespace']),('ordered_action_ids',good['ordered_action_ids']*2),('ordered_action_ids','access_diagnose')]:
            v=copy.deepcopy(good);v[key]=value;variants.append(v)
        v=copy.deepcopy(good);v['shell']='delete';variants.append(v)
        for v in variants:
            r=compose(d,v,'b'*64);self.assertFalse(r['advice_accepted']);self.assertTrue(r['abstained']);self.assertIsNone(r['answer']);self.assertFalse(r['authorizes_execution'])

    def test_rejected_advice_does_not_silently_become_baseline_success(self):
        d=self.status({'completion:/a':500});r=compose(d,None,'b'*64)
        self.assertIsNone(r['answer']);self.assertEqual(d['answer'],r['deterministic_baseline']);self.assertEqual('rejected',r['advice_status'])

    def test_model_request_is_small_bound_and_has_no_operational_facts_to_rewrite(self):
        d=self.status({'completion:/a':500});r=advice_request(d,'candidate','b'*64)
        self.assertEqual(256,r['max_tokens']);self.assertEqual(0,r['temperature']);self.assertNotIn('tools',r)
        self.assertNotIn('assessment',r['response_format']['json_schema']['schema']['properties'])

    def test_inputs_not_mutated(self):
        c=case([observation('request_statuses',{'completion:/a':500})]);original=copy.deepcopy(c);decide(c);self.assertEqual(original,c)

    def test_interpretation_policy_does_not_claim_unobserved_collector_provenance(self):
        d=self.status({'completion:/a':500,'missing_key':401})
        rendered=str(d['answer'])
        self.assertNotIn('collector expectation',rendered)
        self.assertIn('procedure interpretation rule',rendered)

    def test_prepared_status_metadata_also_labels_its_interpretation_basis(self):
        d=self.status({'completion:/a':500})
        self.assertNotIn('collector_contract_role',str(d['prepared_facts']))
        self.assertIn('procedure_interpretation_role',str(d['prepared_facts']))
