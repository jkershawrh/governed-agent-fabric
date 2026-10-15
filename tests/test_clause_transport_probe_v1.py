import copy
import json
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
import clause_transport_probe_v1 as probe
import clause_transport_observation_v1 as observer
from test_clause_transport_observation_v1 import PROFILE, response


def completed():
    return {'outcome': 'completed', 'diagnostics': None,
            'result': observer.validate_response(response(), probe.DATA, PROFILE, 'treatment', 1.0)}


class TransportProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.freeze, self.local = self.root/'freeze.json', self.root/'run'
        self.claims = patch.object(probe, 'CLAIM_ROOT', self.root/'claims')
        self.claims.start(); self.addCleanup(self.claims.stop)
        probe.prepare(PROFILE, self.freeze)

    def run_probe(self, observation=None):
        with patch.object(probe, 'require_ready', return_value='a'*40), \
             patch.object(observer.candidate.proxy, 'credentials', return_value='unused'), \
             patch.object(observer, 'run_worker', return_value=observation or completed()) as worker:
            result = probe.run(PROFILE, self.freeze, self.local, {})
        return result, worker

    def test_public_freeze_excludes_destination_and_cannot_be_overwritten(self):
        self.assertNotIn(PROFILE['api_base'], self.freeze.read_text())
        with self.assertRaises(FileExistsError): probe.prepare(PROFILE, self.freeze)

    def test_profile_and_frozen_source_changes_refused(self):
        with self.assertRaises(ValueError): probe.load(dict(PROFILE, model='other'), self.freeze)
        record = json.loads(self.freeze.read_text()); record['unexpected'] = True
        self.freeze.write_text(json.dumps(record))
        with self.assertRaises(ValueError): probe.load(PROFILE, self.freeze)

    def test_source_and_message_change_refused_before_dispatch(self):
        with patch.object(probe, 'DATA', dict(probe.DATA, excerpt='Different input')), \
             patch.object(observer, 'run_worker') as worker:
            with self.assertRaises(ValueError): probe.run(PROFILE, self.freeze, self.local, {})
            worker.assert_not_called()

    def test_ci_failure_refused_before_claim_or_worker(self):
        with patch.object(probe, 'require_ready', side_effect=ValueError('CI failed')), \
             patch.object(observer, 'run_worker') as worker:
            with self.assertRaises(ValueError): probe.run(PROFILE, self.freeze, self.local, {})
            worker.assert_not_called()
        self.assertFalse((probe.CLAIM_ROOT/(probe.IDENTITY+'.json')).exists())

    def test_exact_ci_and_committed_freeze_required(self):
        # A temporary freeze is not in HEAD; no fabricated CI can make it ready.
        with self.assertRaises(ValueError): probe.require_ready(self.freeze, {'headSha':'a'*40,'status':'completed','conclusion':'success'})

    def test_one_attempt_claim_precedes_worker_and_survives_crash(self):
        def crash(*args):
            self.assertTrue((probe.CLAIM_ROOT/(probe.IDENTITY+'.json')).exists())
            raise RuntimeError('simulated process interruption')
        with patch.object(probe, 'require_ready', return_value='a'*40), \
             patch.object(observer.candidate.proxy, 'credentials', return_value='unused'), \
             patch.object(observer, 'run_worker', side_effect=crash) as worker:
            with self.assertRaises(RuntimeError): probe.run(PROFILE, self.freeze, self.local, {})
            with self.assertRaises(FileExistsError): probe.run(PROFILE, self.freeze, self.root/'other', {})
            self.assertEqual(1, worker.call_count)

    def test_success_is_single_input_only_invocation_and_not_quality_pass(self):
        result, worker = self.run_probe()
        worker.assert_called_once_with(probe.DATA, PROFILE, 'treatment')
        self.assertEqual('GREEN', result.get('mechanics'))
        self.assertEqual(1, result.get('planned_worker_slots'))
        self.assertFalse(result.get('authorizes_execution', True))
        self.assertFalse(result.get('qualifies_task_quality', True))
        self.assertEqual(result, probe.audit(PROFILE, self.freeze, self.local))

    def test_safe_failure_is_retained_and_never_retried(self):
        failure = {'outcome':'adapter_failure','result':None,
                   'diagnostics':observer.diagnostic('completion','timeout')}
        result, worker = self.run_probe(failure)
        self.assertEqual(1, worker.call_count)
        self.assertEqual('RED', result.get('mechanics'))
        self.assertEqual(failure['diagnostics'], result.get('diagnostics'))
        self.assertEqual(result, probe.audit(PROFILE, self.freeze, self.local))

    def test_existing_run_directory_refused_before_dispatch(self):
        self.local.mkdir()
        with patch.object(probe, 'require_ready', return_value='a'*40), \
             patch.object(observer.candidate.proxy, 'credentials', return_value='unused'), \
             patch.object(observer, 'run_worker') as worker:
            with self.assertRaises(FileExistsError): probe.run(PROFILE, self.freeze, self.local, {})
            worker.assert_not_called()

    def test_audit_rejects_changed_result_and_missing_claim(self):
        self.run_probe()
        path = self.local/'result.json'; raw = path.read_bytes()
        record = json.loads(raw); record['observation'] = {'outcome':'completed','result':{},'diagnostics':None}
        path.write_text(json.dumps(record))
        with self.assertRaises(ValueError): probe.audit(PROFILE, self.freeze, self.local)
        path.write_bytes(raw)
        (probe.CLAIM_ROOT/(probe.IDENTITY+'.json')).unlink()
        with self.assertRaises((ValueError, FileNotFoundError)): probe.audit(PROFILE, self.freeze, self.local)

    def test_unsafe_observation_becomes_generic_uncertainty(self):
        failure = {'outcome':'adapter_failure','result':None,
                   'diagnostics':{'phase':'completion','category':'private body',
                                  'http_status':None,'completion_delivery':'indeterminate'}}
        result, worker = self.run_probe(failure)
        self.assertEqual('RED', result.get('mechanics'))
        self.assertNotIn('private body', json.dumps(result))
        self.assertEqual('invalid_worker_protocol', result.get('diagnostics',{}).get('category'))

    def test_ci_identity_status_timestamp_and_origin_are_checked(self):
        valid = {'headSha':'a'*40, 'status':'completed', 'conclusion':'success',
                 'observed_at':probe.now(), 'url':'https://github.com/jkershawrh/governed-agent-fabric/actions/runs/1'}
        with patch.object(observer.candidate.previous, 'require_committed'), \
             patch.object(probe.subprocess, 'run', return_value=SimpleNamespace(stdout='a'*40)):
            self.assertEqual('a'*40, probe.require_ready(self.freeze, valid))
            for field, value in [('headSha','b'*40),('status','in_progress'),('conclusion','failure'),
                                 ('observed_at','2020-01-01T00:00:00+00:00'),
                                 ('observed_at','2090-01-01T00:00:00+00:00'),('url','https://example.test/')]:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    probe.require_ready(self.freeze, dict(valid, **{field:value}))

    def test_source_bytes_and_integer_budget_are_checked(self):
        with patch.object(probe, 'source_hashes', return_value={}):
            with self.assertRaises(ValueError): probe.load(PROFILE, self.freeze)
        record = json.loads(self.freeze.read_text()); record['planned_worker_slots'] = True
        self.freeze.write_text(json.dumps(record))
        with self.assertRaises(ValueError): probe.load(PROFILE, self.freeze)

    def test_deadline_receipt_remains_indeterminate(self):
        receipt = observer.uncertain('worker_deadline', 'completion', 'deadline_exceeded')
        result, worker = self.run_probe(receipt)
        self.assertEqual(1, worker.call_count)
        self.assertEqual('RED', result['mechanics'])
        self.assertEqual('indeterminate', result['diagnostics']['completion_delivery'])
        self.assertEqual(result, probe.audit(PROFILE, self.freeze, self.local))

    def test_invalid_success_does_not_gain_a_pass(self):
        receipt = completed(); receipt['result']['usage']['total_tokens'] = 99999
        result, _ = self.run_probe(receipt)
        self.assertEqual('RED', result['mechanics'])
        self.assertEqual('invalid_worker_protocol', result['diagnostics']['category'])
