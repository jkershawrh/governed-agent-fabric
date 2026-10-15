import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import run_qwen_development_v1 as probe
from test_local_benchmark import case
from test_proxy_inference import profile
import workload_pipeline


class PacedDevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.out = Path(self.directory.name)/'run'
        second = copy.deepcopy(case()); second['id'] = 'second'
        self.bundles = probe.bundles_for([case(), second], profile())

    def test_frozen_plan_preserves_all_cases_and_both_comparators(self):
        self.assertEqual(2, len(self.bundles))
        for bundle in self.bundles:
            self.assertEqual(['cuad-lexical', 'litellm-proxy'],
                             [w['adapter'] for w in bundle['plan']['workloads']])
            self.assertEqual(1, bundle['plan']['workloads'][0]['budgets']['trials'])
            self.assertEqual(bundle['plan']['workloads'][0]['cases'], bundle['plan']['workloads'][1]['cases'])

    def fake(self, bundle, directory):
        directory.mkdir()
        return {'trials': [{'outcome': 'completed', 'quality': 'RED', 'model_calls': 1}],
                'cells': [{'eligible': False}]}

    def test_waits_31_seconds_after_completion_and_keeps_quality_failures(self):
        with patch.object(workload_pipeline, 'run', side_effect=self.fake) as run:
            with patch.object(probe.time, 'monotonic', side_effect=[0, 4, 6, 50]):
                with patch.object(probe.time, 'sleep') as sleep:
                    result = probe.execute(self.bundles, self.out)
        self.assertEqual(2, run.call_count)
        sleep.assert_called_once_with(29)
        self.assertEqual(2, len(result['trials']))
        self.assertEqual(0, result['unrun_cases'])
        self.assertFalse(result['authorizes_execution'])

    def test_mechanical_failure_stops_without_retry_and_retains_remaining_cases(self):
        def failed(bundle, directory):
            directory.mkdir()
            return {'trials': [{'outcome': 'deadline_exceeded', 'quality': 'AMBER'}], 'cells': []}
        with patch.object(workload_pipeline, 'run', side_effect=failed) as run:
            result = probe.execute(self.bundles, self.out)
        self.assertEqual(1, run.call_count)
        self.assertEqual(1, result['unrun_cases'])
        self.assertEqual('mechanical-failure', result['stop_reason'])

    def test_identity_stop_retains_partial_journal_without_new_dispatch(self):
        def drift(bundle, directory):
            directory.mkdir()
            (directory/'trials.jsonl').write_text('{"outcome":"adapter_failure","quality":"AMBER"}\n')
            raise RuntimeError('proxy execution identity changed; stop and reconcile')
        with patch.object(workload_pipeline, 'run', side_effect=drift) as run:
            result = probe.execute(self.bundles, self.out)
        self.assertEqual(1, run.call_count)
        self.assertEqual(1, len(result['trials']))
        self.assertEqual('RuntimeError', result['stop_reason'])
        self.assertEqual(1, result['unrun_cases'])

    def test_output_collision_and_changed_source_refuse_before_calls(self):
        self.out.mkdir()
        with patch.object(workload_pipeline, 'run') as run:
            with self.assertRaises(FileExistsError): probe.execute(self.bundles, self.out)
        run.assert_not_called()
        changed = copy.deepcopy(self.bundles)
        changed[0]['source_sha256_by_file']['proxy_inference.py'] = 'a'*64
        with patch.object(workload_pipeline, 'run') as run:
            with self.assertRaises(ValueError): probe.execute(changed, self.out/'other')
        run.assert_not_called()

    def test_duplicate_or_empty_case_set_is_refused(self):
        for cases in ([], [case(), case()]):
            with self.assertRaises(ValueError): probe.bundles_for(cases, profile())


if __name__ == '__main__': unittest.main()
