"""Real isolated-worker controls; worker configuration is required, never skipped."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import isolated_python


class IsolatedWorkerTests(unittest.TestCase):
    def test_missing_or_mutable_worker_image_fails_closed(self):
        for image in ('', 'python:latest'):
            with self.subTest(image=image), patch.dict(os.environ, {'FABRIC_SANDBOX_IMAGE': image}):
                with self.assertRaises(ValueError):
                    isolated_python.configuration()

    def test_real_worker_has_no_host_credentials_writes_or_network(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = root / 'workspace'
            workspace.mkdir()
            host_marker = root / 'host-only-marker'
            host_marker.write_text('harmless review canary')
            test = '''import os, socket
from pathlib import Path
def test_boundary():
    assert 'FABRIC_HARMLESS_CANARY' not in os.environ
    assert not Path(HOST_PATH).exists()
    try:
        Path('/input/unwanted').write_text('probe')
    except OSError:
        pass
    else:
        raise AssertionError('input mount is writable')
    sock = socket.socket()
    sock.settimeout(0.2)
    try:
        assert sock.connect_ex(('1.1.1.1', 53)) != 0
    finally:
        sock.close()
'''.replace('HOST_PATH', repr(str(host_marker)))
            (workspace / 'test_boundary.py').write_text(test)
            with patch.dict(os.environ, {'FABRIC_HARMLESS_CANARY': 'not-a-secret'}):
                code, output, timed_out = isolated_python.run(workspace, 'pytest', 30)
            self.assertEqual(0, code, output)
            self.assertFalse(timed_out)
            self.assertIsNotNone(isolated_python.test_report(output), output)
            self.assertFalse((workspace / 'unwanted').exists())
            self.assertEqual('harmless review canary', host_marker.read_text())

    def test_missing_empty_skipped_duplicate_and_partial_reports_are_rejected(self):
        complete = {'inventory': ['t'], 'phases': {'t': [['setup', 'passed'], ['call', 'passed'],
                                                       ['teardown', 'passed']]}, 'exit_code': 0}
        valid = 'FABRIC_TEST_REPORT=' + json.dumps(complete)
        self.assertIsNotNone(isolated_python.test_report(valid))
        for text in ('', valid + '\n' + valid,
                     'FABRIC_TEST_REPORT=' + json.dumps({**complete, 'inventory': []}),
                     'FABRIC_TEST_REPORT=' + json.dumps({**complete, 'phases': {'t': [['call', 'passed']]}}),
                     valid.replace('"call", "passed"', '"call", "skipped"')):
            with self.subTest(text=text):
                self.assertIsNone(isolated_python.test_report(text))

    def test_escaping_symlink_is_rejected_before_runtime_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            (workspace / 'escape').symlink_to('/etc/passwd')
            with self.assertRaisesRegex(ValueError, 'without symlinks'):
                isolated_python.run(workspace, 'pytest', 10)
