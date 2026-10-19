"""Regression probes for the October 18 review; no model/provider access."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'qualifications/glm53-coding-cases/run_qualification.py'
spec = importlib.util.spec_from_file_location('reviewed_runner', PATH)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerIntegrity(unittest.TestCase):
    def test_applying_candidate_is_a_static_operation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = root / 'case'
            workspace.mkdir()
            (workspace / 'mod.py').write_text('def f():\n    return 1\n')
            marker = root / 'outside-marker'
            text = '"""Replacement."""\nfrom pathlib import Path\nPath(%r).write_text("probe")\ndef f(): return 2\n' % str(marker)
            runner.apply_response(workspace, '```python\n' + text + '```')
            self.assertFalse(marker.exists(), 'response application must never execute model code')

    def test_successful_exit_without_tests_is_not_acceptance(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            (workspace / 'mod.py').write_text('import os\nos._exit(0)\n')
            (workspace / 'test_mod.py').write_text('import mod\ndef test_required(): assert False\n')
            code, output, failing = runner._pytest(workspace, timeout=20)
            self.assertNotEqual(0, code, 'zero completed tests must fail closed')

    def test_unsupported_multifile_cases_fail_before_measurement(self):
        check = runner.preflight(runner._resolve_transport('http://127.0.0.1:9/v1', 'stub'))
        self.assertFalse(check['ok'])
        self.assertEqual(5, sum('unsupported code layout' in p for p in check['problems']))

    def test_expanded_corpus_does_not_reuse_27_of_30_gate(self):
        manifest = json.loads((runner.ROOT / 'manifest.json').read_text())
        self.assertEqual(54, runner._minimum_accepted(manifest, True))
        with self.assertRaises(ValueError):
            runner._minimum_accepted({'cases': manifest['cases'][:30]}, True)

    def test_unregistered_response_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            runner._minimum_accepted({'cases': ['a'] * 20}, False)

    def test_resume_is_refused_before_credentials_or_model_access(self):
        with patch.object(runner, '_resolve_transport') as transport:
            self.assertEqual(2, runner.main(['--resume', '/nonexistent/old-run']))
            transport.assert_not_called()

    def test_reconstruction_cannot_relabel_retained_observations(self):
        with tempfile.TemporaryDirectory() as temp:
            artifact = Path(temp)
            (artifact / 'response.json').write_text(json.dumps({'tests_hidden': False}))
            (artifact / 'baseline.txt').write_text('FAILED test_x.py::test_one\n')
            (artifact / 'verifier.txt').write_text('1 passed\n')
            with self.assertRaises(ValueError):
                runner._reconstruct(artifact, hide_tests=True)

    def test_existing_case_artifacts_cannot_be_overwritten(self):
        manifest = json.loads((runner.ROOT / 'manifest.json').read_text())
        row = manifest['cases'][0]
        with tempfile.TemporaryDirectory() as temp:
            artifact = Path(temp)
            (artifact / 'workspace').mkdir()
            with patch.object(runner, '_pytest', return_value=(1, 'FAILED x', ['x'])):
                with self.assertRaises(FileExistsError):
                    runner._execute_case(runner.ROOT / 'cases' / row['case_id'], row,
                                         artifact, True, lambda *args: ('', {}, 'stub', 1, 'stop'))

    def test_successful_experiment_retains_immutable_scope_without_external_import(self):
        with tempfile.TemporaryDirectory() as temp:
            corpus = Path(temp)
            case = corpus / 'cases' / 'one'
            (case / 'workspace').mkdir(parents=True)
            (case / 'workspace' / 'source.txt').write_text('one fact')
            (case / 'prompt.md').write_text('Repeat the fact.')
            (case / 'verifier.py').write_text('from pathlib import Path\nassert Path("response.txt").read_text() == "one fact"\n')
            declaration = {'workspace_files': {'source.txt': runner._sha(case / 'workspace/source.txt')},
                           'prompt_sha256': runner._sha(case / 'prompt.md'),
                           'verifier_file': 'verifier.py', 'verifier_sha256': runner._sha(case / 'verifier.py')}
            (case / 'case.json').write_text(json.dumps(declaration))
            row = {'case_id': 'one', 'category': 'response',
                   'case_sha256': runner.sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest()}
            (corpus / 'manifest.json').write_text(json.dumps({'status': 'frozen', 'minimum_accepted': 1,
                                                             'total_cases_target': 1, 'cases': [row]}))
            args = ['--corpus', str(corpus), '--transport', 'http://127.0.0.1:9/v1', '--model', 'stub']
            with patch.object(runner, '_model_call', return_value=('one fact', {}, 'stub', 1, 'stop')) as model:
                with patch.object(runner.urllib.request, 'urlopen') as network:
                    self.assertEqual(3, runner.main(args))
                    model.assert_called_once()
                    network.assert_not_called()
            run = next((corpus / 'results').iterdir())
            summary = json.loads((run / 'run-summary.json').read_text())
            self.assertEqual('passed', summary['quality'])
            self.assertFalse(summary['qualification_exported'])
            self.assertFalse(summary['authorizes_execution'])
            self.assertEqual(1, summary['gates']['total_cases'])
            self.assertTrue(summary['source_unchanged'])
            self.assertTrue((run / 'run-manifest.json').is_file())
            self.assertTrue((run / 'cases/one/attempt.json').is_file())
            before = {str(p): runner._sha(p) for p in run.rglob('*') if p.is_file()}
            self.assertEqual(2, runner.main(args + ['--resume', str(run)]))
            self.assertEqual(before, {str(p): runner._sha(p) for p in run.rglob('*') if p.is_file()})


if __name__ == '__main__':
    unittest.main()
