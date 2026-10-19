"""Keep the runner's original interface scenarios in CI's discovered suite."""
import importlib.util
from pathlib import Path
import unittest


class QualificationRunnerScenarios(unittest.TestCase):
    def test_runner_scenarios_without_model_calls(self):
        path = Path(__file__).resolve().parents[1] / 'qualifications/glm53-coding-cases/run_qualification.py'
        spec = importlib.util.spec_from_file_location('scenario_runner', path)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        self.assertTrue(runner.self_test())
