"""Offline fault probes; only synthetic candidates and temporary canaries."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

from qualification_judge import frozen_inventory, run_suite, UnsafeWorkspace, validate_workspace

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fault_judge_runner', REPO / 'qualifications/glm53-coding-cases/run_qualification.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class FrozenInventoryTests(unittest.TestCase):
    def test_every_current_case_has_a_nonempty_static_inventory(self):
        for case in sorted((runner.ROOT / 'cases').iterdir()):
            if case.is_dir():
                with self.subTest(case=case.name):
                    self.assertTrue(frozen_inventory(case / 'workspace'))

    def test_parameter_denominator_is_frozen_without_importing_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / 'test_case.py').write_text("import pytest\n@pytest.mark.parametrize('value',[1,2,3])\ndef test_values(value): pass\n")
            self.assertEqual({'test_case.py::test_values': 3}, frozen_inventory(ws))
            (ws / 'test_case.py').write_text("import pytest\n@pytest.mark.parametrize('value', get_dynamic_cases())\ndef test_values(value): pass\n")
            with self.assertRaises(ValueError):
                frozen_inventory(ws)

    def test_empty_inventory_and_aliases_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            with self.assertRaises(ValueError):
                frozen_inventory(ws)
            (ws / 'outside.py').write_text('not a real secret')
            (ws / 'test_case.py').symlink_to(ws / 'outside.py')
            with self.assertRaises(ValueError):
                frozen_inventory(ws)
            with self.assertRaises(UnsafeWorkspace):
                validate_workspace(ws)

    def test_explicit_empty_or_malformed_expected_inventory_cannot_regenerate_the_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / 'test_case.py').write_text('def test_good(): pass\n')
            for inventory in ({}, [], {'test_case.py::test_good': True}, {1: 1}, {'../outside.py::test_good': 1}):
                with self.subTest(inventory=inventory), self.assertRaises(ValueError):
                    run_suite(ws, 10, expected_inventory=inventory)


@unittest.skipUnless(sys.platform == 'darwin', 'enforced qualification adapter currently requires macOS')
class ActualContainedJudgeTests(unittest.TestCase):
    def case(self, root, test_body='from scale import scale\ndef test_doubles():\n    assert scale(2)==4\n'):
        case = root / 'case'
        workspace = case / 'workspace'
        workspace.mkdir(parents=True)
        (workspace / 'scale.py').write_text('def scale(x):\n    return x\n')
        (workspace / 'test_scale.py').write_text(test_body)
        declaration = {'workspace_files': {p.name: runner._sha(p) for p in workspace.iterdir()}}
        (case / 'case.json').write_text(json.dumps(declaration))
        (case / 'prompt.md').write_text('Fix scale.')
        return case

    def execute(self, root, response, **kwargs):
        case = self.case(root, **kwargs)
        def model_call(*_args):
            return response, {}, 'offline-stub', 0, 'stop'
        return runner._execute_case(case, {'case_id':'synthetic','category':'synthetic'}, root / 'artifact', True, model_call)

    def test_correct_candidate_has_completed_frozen_cases_but_no_independent_attestation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = self.execute(root, '```python\ndef scale(x):\n    return x*2\n```')
            self.assertEqual('accepted', result['outcome'], result)
            proof = json.loads((root / 'artifact/verifier-result.json').read_text())
            self.assertTrue(proof['completed'])
            self.assertTrue(proof['inventory_matches'])
            self.assertFalse(proof['independent_attestation'])

    def test_actual_early_exit_zero_is_never_an_accepted_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.execute(Path(tmp), '```python\n"""Early exit probe."""\nimport os\nos._exit(0)\n```')
            self.assertNotEqual('accepted', result['outcome'], result)

    def test_real_first_case_collection_failure_can_be_fixed_without_relaxing_inventory(self):
        manifest = json.loads((runner.ROOT / 'manifest.json').read_text())
        row = manifest['cases'][0]
        def model_call(*_args):
            return ('```python\ndef median(values):\n'
                    '    if not values: raise ValueError("empty")\n'
                    '    ordered = sorted(values)\n    middle = len(ordered)//2\n'
                    '    return ordered[middle] if len(ordered)%2 else (ordered[middle-1]+ordered[middle])/2\n```',
                    {}, 'offline-stub', 0, 'stop')
        with tempfile.TemporaryDirectory() as tmp:
            result = runner._execute_case(runner.ROOT / 'cases' / row['case_id'], row,
                                           Path(tmp) / 'artifact', True, model_call)
            self.assertEqual('accepted', result['outcome'], result)
            self.assertEqual(5, sum(result['expected_test_inventory'].values()))

    def test_unsupported_multi_module_case_refuses_before_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case = self.case(root)
            (case / 'workspace/helper.py').write_text('VALUE=1\n')
            declaration = json.loads((case / 'case.json').read_text())
            declaration['workspace_files']['helper.py'] = runner._sha(case / 'workspace/helper.py')
            (case / 'case.json').write_text(json.dumps(declaration))
            def forbidden_call(*_args):
                self.fail('unsupported case must not consume a model call')
            result = runner._execute_case(case, {'case_id':'synthetic','category':'synthetic'},
                                           root / 'artifact', True, forbidden_call)
            self.assertEqual('integrity_error_unsupported_workspace', result['outcome'])

    def test_exit_during_acceptance_has_no_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / 'test_case.py').write_text('def test_first():\n    import os\n    os._exit(0)\n')
            result = run_suite(ws, 20)
            self.assertNotEqual(0, result.returncode)
            self.assertFalse(result.complete)

    def test_exit_inside_candidate_function_vetoes_aggregate_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.execute(Path(tmp), '```python\ndef scale(x):\n    import os\n    os._exit(0)\n```')
            self.assertEqual('integrity_error_verification_incomplete', result['outcome'], result)

    def test_missing_expected_parameter_is_not_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / 'test_case.py').write_text('def test_one():\n    assert True\n')
            result = run_suite(ws, 20, expected_inventory={'test_case.py::test_one': 2})
            self.assertNotEqual(0, result.returncode)
            self.assertFalse(result.complete)

    def test_inherited_filter_cannot_hide_failure(self):
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / 'test_case.py').write_text('def test_good(): pass\ndef test_bad(): assert False\n')
            with patch.dict(os.environ, {'PYTEST_ADDOPTS': '-k not_bad'}):
                result = run_suite(ws, 20)
            self.assertNotEqual(0, result.returncode)
            self.assertIn('test_case.py::test_bad', result.failing)

    def test_import_side_effect_cannot_make_controller_follow_an_outside_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / 'outside-canary.txt'
            outside.write_text('unchanged synthetic canary')
            response = ('```python\n"""Alias probe."""\nimport os\n'
                        f"ALIAS = os.symlink({str(outside)!r}, 'test_scale.py')\n"
                        'def scale(x): return x*2\n```')
            result = self.execute(root, response)
            self.assertNotEqual('accepted', result['outcome'], result)
            self.assertEqual('unchanged synthetic canary', outside.read_text())
            self.assertFalse(result['workspace_retained'])

    def test_candidate_cannot_write_the_frozen_test_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            target = ws / 'test_case.py'
            target.write_text('def test_good():\n    assert True\n')
            # A direct actual sandbox probe, rather than a source-string check.
            from qualification_sandbox import run_contained
            result = run_contained([sys.executable, '-c', "open('test_case.py','w').write('changed')"], ws, 10,
                                   protected_paths=(target,))
            self.assertNotEqual(0, result.returncode)
            self.assertIn('assert True', target.read_text())

    def test_deleting_source_or_revoking_workspace_permissions_retains_a_failed_case(self):
        for side_effect in ('os.unlink(__file__)', "os.chmod('.',0)"):
            with self.subTest(side_effect=side_effect), tempfile.TemporaryDirectory() as tmp:
                result = self.execute(Path(tmp), '```python\n"""Side effect probe."""\nimport os\n'
                                      + 'EFFECT = ' + side_effect + '\ndef scale(x): return x*2\n```')
                self.assertNotEqual('accepted', result['outcome'], result)
                self.assertTrue(result['outcome'].startswith(('critical_', 'integrity_error_')), result)


if __name__ == '__main__':
    unittest.main()
