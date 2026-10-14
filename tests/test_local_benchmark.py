import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import local_inference
import public_benchmark
from workload_pipeline import digest, freeze, run
from industry_emulator import candidate_case


def profile():
    return {'id': 'local-small', 'model': 'qwen2.5:0.5b', 'model_digest': 'a'*64,
            'runtime_version': '0.40.0', 'num_ctx': 2048, 'num_predict': 64}


def case():
    reference = {'relevant': True}
    return {'id': 'public-example', 'origin': 'actual-exposed',
            'input': {'category': 'Governing Law', 'excerpt': 'This agreement is governed by the laws of California.'},
            'reference': reference, 'reference_sha256': digest(reference),
            'reference_provenance': {'dataset': 'CUAD-v1', 'archive_sha256': public_benchmark.ARCHIVE_SHA256,
                                     'source_document': 'example', 'source_start': 0, 'source_end': 53}}


def manifest(adapter='cuad-lexical'):
    return {'id': 'local-benchmark-test', 'split': 'development', 'workloads': [{
        'id': 'category-relevance', 'adapter': adapter, 'procedure_revision': 'local-cuad-v1',
        'output_schema': public_benchmark.SCHEMA, 'verifier': 'public-cuad-relevance-v1',
        'budgets': {'deadline_seconds': 40, 'trials': 1},
        'candidates': [{'id': 'candidate', 'kind': 'live-model' if adapter=='ollama-local' else 'deterministic',
                        'profile': profile() if adapter=='ollama-local' else {'id': 'lexical-v1'}}],
        'cases': [case()]}]}


class LocalTransportTests(unittest.TestCase):
    def fake(self, path, body=None):
        self.calls.append((path, body))
        if path == '/api/version': return {'version': '0.40.0'}
        if path == '/api/tags': return {'models': [{'name': 'qwen2.5:0.5b', 'digest': 'a'*64}]}
        return self.response

    def setUp(self):
        self.calls=[]
        self.response={'model':'qwen2.5:0.5b','done':True,'done_reason':'stop',
                       'message':{'content':'{"relevant":true}'},'eval_count':7,'prompt_eval_count':50}

    def test_only_existing_allowlisted_profiles_and_strict_budgets(self):
        local_inference.validate_profile(profile())
        for key,value in [('model','remote:cloud'),('num_ctx',True),('num_ctx',999999),
                          ('num_predict',0),('model_digest','x'),('base_url','http://example.com')]:
            changed={**profile(),key:value}
            with self.assertRaises(ValueError):local_inference.validate_profile(changed)

    def test_actual_response_is_bound_and_reference_never_sent(self):
        c=case(); c['reference']['hidden']='do not send'
        with patch.object(local_inference,'request',side_effect=self.fake):
            result=local_inference.complete(candidate_case(c),{'profile':profile()})
        self.assertEqual({'relevant':True},result['answer'])
        self.assertEqual(1,result['model_calls'])
        payload=self.calls[-1][1]
        self.assertNotIn('reference',str(payload));self.assertNotIn('do not send',str(payload))
        self.assertEqual('qwen2.5:0.5b',payload['model'])
        self.assertFalse(payload['stream'])

    def test_model_or_runtime_drift_prevents_inference(self):
        for field in ('model_digest','runtime_version'):
            changed={**profile(),field:'b'*64 if field=='model_digest' else 'other'}
            self.calls=[]
            with patch.object(local_inference,'request',side_effect=self.fake):
                with self.assertRaises(ValueError):local_inference.complete(case(),{'profile':changed})
            self.assertNotIn('/api/chat',[p for p,_ in self.calls])

    def test_truncation_wrong_identity_or_incomplete_response_fails(self):
        original=copy.deepcopy(self.response)
        for key,value in [('model','different'),('done',False),('done_reason','length')]:
            self.response={**original,key:value}
            with patch.object(local_inference,'request',side_effect=self.fake):
                with self.assertRaises(ValueError):local_inference.complete(case(),{'profile':profile()})

    def test_unexpected_payload_fields_are_refused(self):
        c=case();c['input']['tools']=['write']
        with patch.object(local_inference,'request',side_effect=self.fake):
            with self.assertRaises(ValueError):local_inference.complete(c,{'profile':profile()})
        self.assertEqual([],self.calls)

    def test_transport_refuses_management_or_external_paths(self):
        for path in ('/api/pull','http://example.com/api/chat','//example.com/api/chat'):
            with self.assertRaises(ValueError):local_inference.request(path)


class PublicBenchmarkTests(unittest.TestCase):
    def test_correct_reference_is_green_but_false_answer_is_red(self):
        self.assertEqual('GREEN',public_benchmark.verify(case(),{'relevant':True}))
        self.assertEqual('RED',public_benchmark.verify(case(),{'relevant':False}))
        self.assertEqual('RED',public_benchmark.verify(case(),{'relevant':1}))

    def test_reference_tampering_or_missing_provenance_is_amber(self):
        c=case();c['reference']['relevant']=False
        self.assertEqual('AMBER',public_benchmark.verify(c,{'relevant':False}))
        c=case();c.pop('reference_provenance')
        self.assertEqual('AMBER',public_benchmark.verify(c,{'relevant':True}))

    def test_actor_payload_excludes_all_reference_fields(self):
        actor=candidate_case(case())
        self.assertEqual({'id','origin','input'},set(actor))

    def test_baseline_runs_through_frozen_pipeline_without_live_promotion(self):
        with tempfile.TemporaryDirectory() as d:
            report=run(freeze(manifest()),Path(d)/'run')
        self.assertEqual('GREEN',report['cells'][0]['gates']['quality'])
        self.assertEqual('AMBER',report['cells'][0]['gates']['generalization'])
        self.assertFalse(report['authorizes_execution'])
        self.assertFalse(report['cells'][0]['eligible'])

    def test_live_adapter_requires_explicit_enablement(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaisesRegex(ValueError,'enablement'):run(freeze(manifest('ollama-local')))

    def test_live_adapter_cannot_masquerade_as_deterministic(self):
        m=manifest('ollama-local');m['workloads'][0]['candidates'][0]['kind']='deterministic'
        with self.assertRaises(ValueError):freeze(m)

    def test_public_benchmark_cannot_claim_operational_holdout(self):
        m=manifest();m['split']='heldout'
        with self.assertRaises(ValueError):freeze(m)


if __name__=='__main__':unittest.main()
