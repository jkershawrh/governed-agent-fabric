import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import clause_decision as c
from scripts import run_three_way_qualification_v1 as runner
import workload_pipeline as pipeline


class ThreeWayRunnerTests(unittest.TestCase):
    def setUp(self):
        self.profile={'id':'qwen-three-way-v1','api_base':'https://example.test/v1','model':'test','system_fingerprint':'fp','max_tokens':64,'timeout_seconds':30}
        self.cases=c.load_references()['cohorts']['qualification40'][:2]
        self.bundles=runner.bundles_for(self.cases,self.profile)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name)/'run'

    def result(self,**override):
        model={'outcome':'completed','quality':'RED','model_calls_attempted':1,'usage':{'total_tokens':100}}
        model.update(override)
        return {'trials':[{'outcome':'completed','quality':'RED'},model],'cells':[]}

    def test_all_plans_bind_exact_cases_version_and_source_before_dispatch(self):
        runner.validate_bundles(self.bundles)
        for mutation in ('source','case','procedure'):
            changed=copy.deepcopy(self.bundles)
            if mutation=='source':changed[0]['source_sha256_by_file']['clause_decision.py']='0'*64
            else:
                w=changed[0]['plan']['workloads'][1]
                if mutation=='case':w['cases'][0]['input']['excerpt']='tampered'
                else:w['procedure_revision']='legacy'
                changed[0]['plan_sha256']=pipeline.digest(changed[0]['plan'])
            with patch.object(pipeline,'run') as run:
                with self.assertRaises(ValueError):runner.execute(changed,self.out)
            run.assert_not_called()

    def test_quality_disagreement_continues_and_completion_pacing_is_enforced(self):
        with patch.object(pipeline,'run',return_value=self.result()) as run, patch.object(runner.time,'monotonic',return_value=1), patch.object(runner.time,'sleep') as sleep:
            report=runner.execute(self.bundles,self.out)
        self.assertEqual(2,run.call_count);sleep.assert_called_once_with(31)
        self.assertEqual(4,len(report['trials']));self.assertEqual(0,report['unrun_cases'])
        self.assertIsNone(report['stop_reason'])

    def test_mechanical_or_context_or_missing_usage_failure_stops_without_retry(self):
        for override in ({'outcome':'adapter_failure'},{'usage':{'total_tokens':4097}},{'usage':{'total_tokens':None}}):
            with self.subTest(override=override),tempfile.TemporaryDirectory() as d:
                with patch.object(pipeline,'run',return_value=self.result(**override)) as run:
                    report=runner.execute(self.bundles,Path(d)/'run')
                self.assertEqual(1,run.call_count);self.assertEqual(1,report['unrun_cases'])
                self.assertIsNotNone(report['stop_reason']);self.assertEqual(0,report['automatic_retries'])

    def test_exception_preserves_partial_journal_and_does_not_restart(self):
        def failed(bundle,directory):
            directory.mkdir();(directory/'trials.jsonl').write_text('{"outcome":"adapter_failure"}\n')
            raise RuntimeError('identity changed')
        with patch.object(pipeline,'run',side_effect=failed) as run:
            report=runner.execute(self.bundles,self.out)
        self.assertEqual(1,run.call_count);self.assertEqual(1,len(report['trials']))
        self.assertEqual('RuntimeError',report['stop_reason'])

    def test_output_collision_and_duplicate_cases_are_refused(self):
        self.out.mkdir()
        with patch.object(pipeline,'run') as run:
            with self.assertRaises(FileExistsError):runner.execute(self.bundles,self.out)
        run.assert_not_called()
        for cases in ([],[self.cases[0],self.cases[0]]):
            with self.assertRaises(ValueError):runner.bundles_for(cases,self.profile)
