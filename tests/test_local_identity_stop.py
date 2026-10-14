import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import workload_pipeline
from test_local_benchmark import manifest


class IdentityStopTests(unittest.TestCase):
    def test_changed_local_identity_stops_remaining_attempts_and_retains_partial_record(self):
        plan = manifest('ollama-local')
        plan['workloads'][0]['budgets']['trials'] = 2
        failure = subprocess.CalledProcessError(1, [], output=json.dumps({'adapter_error_type': 'LocalIdentityChanged'}))
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'run'
            with patch.dict(os.environ, {'FOLSOM_LOCAL_INFERENCE_ENABLED': '1'}):
                with patch.object(workload_pipeline.subprocess, 'run', side_effect=failure) as worker:
                    with self.assertRaisesRegex(RuntimeError, 'identity'):
                        workload_pipeline.run(workload_pipeline.freeze(plan), target)
            self.assertEqual(1, worker.call_count)
            stop = json.loads((target/'execution-stop.json').read_text())
            self.assertEqual(2, stop['planned_trials'])
            self.assertEqual(1, stop['recorded_trials'])
            self.assertEqual(1, stop['unrun_trials'])
            self.assertFalse(stop['authorizes_execution'])
            self.assertEqual(1, len((target/'trials.jsonl').read_text().splitlines()))


if __name__ == '__main__':
    unittest.main()
