import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import local_inference
import public_benchmark
import workload_pipeline
from industry_emulator import candidate_case
from test_local_benchmark import case, manifest, profile


def revised_manifest():
    plan = manifest('ollama-local')
    workload = plan['workloads'][0]
    workload['adapter'] = 'ollama-local-fewshot'
    workload['procedure_revision'] = 'local-cuad-fewshot-v2'
    return plan


class ProcedureV2Tests(unittest.TestCase):
    def test_demonstrations_do_not_leak_evaluation_references(self):
        c = case()
        c['reference_provenance']['secret_marker'] = 'never-send-evaluation-reference'
        messages = local_inference.build_messages(candidate_case(c)['input'], 'fewshot-v2')
        final_input = json.loads(messages[-1]['content'])
        self.assertEqual(c['input']['excerpt'], final_input['excerpt'])
        self.assertEqual(c['input']['category'], final_input['category'])
        self.assertEqual({'category', 'definition', 'excerpt'}, set(final_input))
        self.assertNotIn('never-send-evaluation-reference', json.dumps(messages))
        examples = [json.loads(m['content']) for m in messages if m['role'] == 'assistant']
        self.assertEqual(2, examples.count({'relevant': True}))
        self.assertEqual(2, examples.count({'relevant': False}))

    def test_unknown_procedure_is_refused_before_network(self):
        with patch.object(local_inference, 'request') as request:
            with self.assertRaises(ValueError):
                local_inference.complete(case(), {'profile': profile()}, procedure='unregistered')
        request.assert_not_called()

    def test_direct_procedure_retains_one_unaugmented_task(self):
        messages = local_inference.build_messages(case()['input'], 'direct-v1')
        self.assertEqual(['system', 'user'], [m['role'] for m in messages])
        self.assertEqual(case()['input']['excerpt'], json.loads(messages[-1]['content'])['excerpt'])

    def test_revised_adapter_requires_live_enablement(self):
        bundle = workload_pipeline.freeze(revised_manifest())
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'enablement'):
                workload_pipeline.run(bundle)

    def test_revised_adapter_refuses_mismatched_binding(self):
        workload_pipeline.freeze(revised_manifest())
        for field, value in [('procedure_revision', 'local-cuad-v1'),
                             ('verifier', None), ('output_schema', {'type': 'object'})]:
            plan = revised_manifest()
            plan['workloads'][0][field] = value
            with self.assertRaises(ValueError):
                workload_pipeline.freeze(plan)
        plan = revised_manifest()
        plan['workloads'][0]['candidates'][0]['kind'] = 'deterministic'
        with self.assertRaises(ValueError):
            workload_pipeline.freeze(plan)

    def test_new_adapter_invokes_registered_procedure(self):
        with patch.object(local_inference, 'complete', return_value={'answer': {'relevant': True}}) as complete:
            workload_pipeline.invoke('ollama-local-fewshot', candidate_case(case()), {'profile': profile()})
        self.assertEqual('fewshot-v2', complete.call_args.kwargs['procedure'])

    def test_revised_trial_journals_call_and_grade_without_promoting(self):
        response = subprocess.CompletedProcess([], 0, json.dumps({'answer': {'relevant': True}, 'model_calls': 1}))
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {'FOLSOM_LOCAL_INFERENCE_ENABLED': '1'}):
                with patch.object(workload_pipeline.subprocess, 'run', return_value=response):
                    report = workload_pipeline.run(workload_pipeline.freeze(revised_manifest()), Path(directory)/'run')
            rows = [json.loads(line) for line in (Path(directory)/'run/trials.jsonl').read_text().splitlines()]
        self.assertEqual(1, report['model_calls_attempted'])
        self.assertEqual('live-local', rows[0]['execution_mode'])
        self.assertEqual('GREEN', rows[0]['quality'])
        self.assertEqual('AMBER', report['cells'][0]['gates']['generalization'])
        self.assertFalse(report['cells'][0]['eligible'])
        self.assertFalse(report['authorizes_execution'])


class UnusedContractSamplingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.archive = Path(self.directory.name)/'fixture.zip'
        documents = []
        for index in range(18):
            title = 'document-' + str(index)
            context = ('This agreement is governed by California law. ' + 'x'*1800 + 'y'*1800)
            questions = [{'id': title+'__'+category, 'answers': [{'answer_start': 0, 'text': 'This agreement'}]}
                         for category in public_benchmark.DEFINITIONS]
            documents.append({'title': title, 'paragraphs': [{'context': context, 'qas': questions}]})
        with zipfile.ZipFile(self.archive, 'w') as archive:
            archive.writestr('test.json', json.dumps({'data': documents}))
        self.patch = patch.object(public_benchmark, 'ARCHIVE_SHA256', hashlib.sha256(self.archive.read_bytes()).hexdigest())
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_source_contract_exclusion_applies_across_categories_and_windows(self):
        excluded = {'document-1', 'document-2', 'document-3', 'document-4'}
        result = public_benchmark.prepare(self.archive, excluded_documents=excluded, seed='test-v2', per_label=2)
        names = [c['reference_provenance']['source_document'] for c in result['cases']]
        self.assertFalse(set(names) & (excluded | {'document-0'}))
        self.assertEqual(8, len(result['cases']))
        for category in public_benchmark.DEFINITIONS:
            cases = [c for c in result['cases'] if c['input']['category'] == category]
            self.assertEqual(4, len({c['reference_provenance']['source_document'] for c in cases}))
            self.assertEqual(2, sum(c['reference']['relevant'] for c in cases))
        self.assertEqual(sorted(excluded), result['selection']['excluded_documents'])

    def test_sampling_repeats_without_new_case_selection(self):
        first = public_benchmark.prepare(self.archive, excluded_documents={'document-1'}, seed='test-v2', per_label=2)
        second = public_benchmark.prepare(self.archive, excluded_documents={'document-1'}, seed='test-v2', per_label=2)
        self.assertEqual(first, second)

    def test_insufficient_unused_contracts_fail_without_reuse(self):
        with self.assertRaisesRegex(ValueError, 'Insufficient'):
            public_benchmark.prepare(self.archive, excluded_documents={'document-'+str(i) for i in range(1, 17)}, seed='test-v2', per_label=2)

    def test_invalid_selection_parameters_are_rejected(self):
        for settings in ({'per_label': True}, {'per_label': 0}, {'seed': ''},
                         {'excluded_documents': 'document-1'}, {'excluded_documents': [3]}):
            with self.assertRaises(ValueError):
                public_benchmark.prepare(self.archive, **settings)


if __name__ == '__main__':
    unittest.main()
