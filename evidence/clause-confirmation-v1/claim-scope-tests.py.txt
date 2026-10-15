import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import clause_decision as clause
import clause_evidence_alignment as candidate
import clause_confirmation as confirmation
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v3 as development
from scripts import run_clause_evidence_v5 as v5_runner
from scripts import run_clause_confirmation_v1 as cli


class ConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.profile = {'id': 'test', 'api_base': 'https://example.test/v1',
                        'model': 'qwen3-4b-instruct-2507-cpu', 'system_fingerprint': 'b11610-091b6a7fc',
                        'max_tokens': 128, 'timeout_seconds': 30}

    def fixture_report(self):
        # Only the already-exposed nine-case diagnostic is evaluated in unit tests.
        bundles = development.bundles_for('probe', self.profile, implementation=candidate)
        original = [json.loads(s) for s in Path('evidence/clause-evidence-v5/probe-results/trials.jsonl').read_text().splitlines()]
        rows = []
        for i, bundle in enumerate(bundles):
            for j, workload in enumerate(bundle['plan']['workloads']):
                row = copy.deepcopy(original[2 * i + j])
                row.update(candidate_id=workload['candidates'][0]['id'], binding_sha256=pipeline.digest(development.binding(workload)))
                rows.append(row)
        return bundles, {'trials': rows, 'visited_cases': 9, 'planned_cases': 9,
                         'planned_decisions': 18, 'unrun_decisions': 0, 'stop_reason': None}

    def test_confirmation_metadata_and_plans_preserve_original_exposure_and_references(self):
        cases = confirmation.cases()
        self.assertEqual(40, len(cases))
        self.assertTrue(all(c['origin'] == 'actual-exposed' for c in cases))
        unused = {c['id'] for c in cases}
        development_ids = {c['id'] for c in clause.load_references()['cohorts']['qualification40']}
        self.assertFalse(unused & development_ids)
        bundles = confirmation.bundles_for(self.profile)
        confirmation.validate_bundles(bundles)
        self.assertTrue(all(b['plan']['split'] == 'development' for b in bundles))
        for changed in (bundles[:-1], bundles[::-1]):
            with self.assertRaises(ValueError): confirmation.validate_bundles(changed)
        altered = copy.deepcopy(bundles)
        altered[0]['plan']['workloads'][1]['procedure_revision'] = 'another-version'
        with self.assertRaises(ValueError): confirmation.validate_bundles(altered)

    def test_development_cannot_be_substituted_as_confirmation(self):
        bundles, report = self.fixture_report()
        with self.assertRaises(ValueError): confirmation.validate_bundles(bundles)
        metrics = confirmation._summarize(report, bundles)
        self.assertTrue(metrics['stage_passed'])
        self.assertEqual(4, metrics['candidate_statistics']['model-v5']['raw_correct'])
        self.assertEqual(3, metrics['candidate_statistics']['model-v5']['accepted_completions'])
        self.assertEqual(6, metrics['candidate_statistics']['model-v5']['correct_review_requests'])

    def test_changed_trace_identity_reference_grade_duplicates_and_pacing_are_refused(self):
        bundles, report = self.fixture_report()
        for key, value in [('evidence_check', {}), ('reported_model', 'other'), ('quality', 'RED'),
                           ('output_sha256', '0' * 64), ('binding_sha256', '0' * 64), ('automatic_retries', 1)]:
            changed = copy.deepcopy(report)
            changed['trials'][1][key] = value
            with self.assertRaises(ValueError, msg=key): confirmation._summarize(changed, bundles)
        changed = copy.deepcopy(report)
        changed['trials'].append(changed['trials'][1])
        with self.assertRaises(ValueError): confirmation._summarize(changed, bundles)
        changed = copy.deepcopy(report)
        changed['trials'][3]['started_at'] = changed['trials'][1]['finished_at']
        with self.assertRaises(ValueError): confirmation._summarize(changed, bundles)

    def test_wrong_missing_late_stopped_and_invalid_usage_preserve_failed_denominators(self):
        bundles, report = self.fixture_report()
        for mode in ('wrong', 'missing', 'late', 'stopped', 'usage'):
            changed = copy.deepcopy(report)
            row = changed['trials'][-1]
            if mode == 'wrong':
                checked = candidate.check(bundles[-1]['plan']['workloads'][1]['cases'][0]['input'], {'decision': 'irrelevant', 'evidence': None, 'fact': None})
                answer = checked.pop('answer')
                row.update(checked, output=answer, output_sha256=pipeline.digest(answer), quality='RED')
            elif mode == 'missing':
                changed['trials'].pop()
                changed['unrun_decisions'] = 1
            elif mode == 'late': row['local_elapsed_seconds'] = 41
            elif mode == 'stopped': changed['stop_reason'] = 'mechanical-failure'
            else: row['usage']['total_tokens'] = None
            metrics = confirmation._summarize(changed, bundles)
            self.assertFalse(metrics['stage_passed'], mode)
            self.assertEqual(18, metrics['planned_decisions'])
            self.assertEqual(9, metrics['candidate_statistics']['model-v5']['planned'])

    def test_changed_deterministic_baseline_is_refused_even_with_consistent_grade_and_hash(self):
        bundles, report = self.fixture_report()
        row = report['trials'][0]
        row['output'] = {'decision': 'needs_review'}
        row['output_sha256'] = pipeline.digest(row['output'])
        row['quality'] = 'GREEN' if row['output'] == bundles[0]['plan']['workloads'][0]['cases'][0]['reference'] else 'RED'
        with self.assertRaises(ValueError): confirmation._summarize(report, bundles)

    def test_active_failed_or_source_changed_development_cannot_open_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            phases = {phase: development.bundles_for(phase, self.profile, implementation=candidate) for phase in ('probe', 'qualification')}
            raw = (json.dumps(phases, indent=2) + '\n').encode()
            (root / 'bundles.json').write_bytes(raw)
            record = {'schema_version': 'fabric.clause-evidence-freeze/v5',
                      'source_sha256': {n: hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in v5_runner.SOURCES},
                      'pipeline_sources': pipeline.sources(), 'local_bundles_sha256': hashlib.sha256(raw).hexdigest(),
                      'runtime_profile_sha256': pipeline.digest(self.profile)}
            freeze = root / 'freeze.json'
            freeze.write_text(json.dumps(record))
            with patch.object(development, 'audit', side_effect=ValueError('Phase is still active')):
                with self.assertRaises(ValueError): confirmation.verify_development(root, freeze)
            with patch.object(development, 'audit', return_value=({'stage_passed': False}, {'trials': []})):
                with self.assertRaises(ValueError): confirmation.verify_development(root, freeze)
            record['pipeline_sources']['clause_evidence_alignment.py'] = '0' * 64
            freeze.write_text(json.dumps(record))
            with self.assertRaises(ValueError): confirmation.verify_development(root, freeze)

    def test_confirmed_usage_or_duplicate_claim_prevents_fresh_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'trials.jsonl').write_text(json.dumps({'case_id': 'test-confirmation', 'model_calls_attempted': 1}) + '\n')
            with self.assertRaises(ValueError): confirmation.verify_unused(root, {'test-confirmation'})
            receipt = confirmation.verify_unused(root, {'different-case'})
            self.assertEqual(0, receipt['confirmation_id_occurrences'])
            marker = root / 'access-started.json'
            with patch.object(confirmation, 'CLAIM_ROOT', root / '.clause-confirmation-claims', create=True):
                confirmation.claim_run(marker, 'a' * 64)
                with self.assertRaises(FileExistsError): confirmation.claim_run(marker, 'a' * 64)

    def test_a_claim_consumes_the_cohort_even_before_journals_and_across_run_directories(self):
        ids = {c['id'] for c in confirmation.cases()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, second = root / 'first', root / 'second'
            first.mkdir(); second.mkdir()
            with patch.object(confirmation, 'CLAIM_ROOT', root / '.clause-confirmation-claims', create=True):
                confirmation.claim_run(first / 'access-started.json', 'a' * 64)
                with self.assertRaises(ValueError): confirmation.verify_unused(root, ids)
                with self.assertRaises(FileExistsError): confirmation.claim_run(second / 'access-started.json', 'b' * 64)
                # Simulate a crash window where only the shared claim survives.
                (first / 'access-started.json').unlink()
                with self.assertRaises(ValueError): confirmation.verify_unused(root, ids)

    def test_journal_mismatch_or_active_report_cannot_produce_a_public_audit(self):
        bundles, report = self.fixture_report()
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp)
            run = local / 'run'
            run.mkdir()
            (run / 'report.json').write_text(json.dumps(report))
            # Exposed fixture only: bypass the production cohort gate to reach journal checks.
            with patch.object(confirmation, 'validate_bundles'):
                with self.assertRaises(ValueError): confirmation.audit(local, bundles)
                active = copy.deepcopy(report)
                active['visited_cases'] = 8
                (run / 'report.json').write_text(json.dumps(active))
                with self.assertRaises(ValueError): confirmation.audit(local, bundles)

    def test_cli_preserves_selected_profile_and_claims_at_most_once_without_inference(self):
        profile = dict(self.profile, id='test-evidence-128')
        selected = {'profile': profile, 'receipt': {'last_finished_at': '2026-10-14T00:00:00+00:00', 'test_fixture': True}}
        inventory = {'journal_files': 0, 'journal_rows': 0, 'confirmation_id_occurrences': 0, 'files': [], 'scope': 'unit fixture'}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local, frozen, connection = root / 'local', root / 'freeze.json', root / 'connection.json'
            shared = ['--development-local', str(root / 'development'), '--development-freeze', str(root / 'development.json'),
                      '--local-dir', str(local), '--freeze', str(frozen)]
            actual = {k: profile[k] for k in ('api_base', 'model', 'system_fingerprint')}
            actual.update(id='test', api_key_file=str(root / 'never-read.key'))
            connection.write_text(json.dumps(dict(actual, model='substituted')))
            with patch.object(confirmation, 'verify_development', return_value=selected), \
                 patch.object(confirmation, 'verify_unused', return_value=inventory), \
                 patch.object(confirmation, 'CLAIM_ROOT', root / '.clause-confirmation-claims', create=True), \
                 patch('proxy_inference.credentials'), patch.dict(os.environ), \
                 patch.object(cli, 'execute', return_value={'stop_reason': None}) as execute, redirect_stdout(io.StringIO()):
                with patch('sys.argv', ['confirmation', 'freeze'] + shared):
                    self.assertEqual(0, cli.main())
                self.assertFalse((local / 'access-started.json').exists())
                run = ['confirmation', 'run'] + shared + ['--connection', str(connection)]
                with patch('sys.argv', run):
                    with self.assertRaises(ValueError): cli.main()
                execute.assert_not_called()
                self.assertFalse((local / 'access-started.json').exists())
                connection.write_text(json.dumps(actual))
                with patch('sys.argv', run):
                    self.assertEqual(0, cli.main())
                self.assertEqual(1, execute.call_count)
                access = json.loads((local / 'access-started.json').read_text())
                self.assertTrue(access['cohort_consumed_for_fresh_selection'])
                with patch('sys.argv', run):
                    with self.assertRaises(FileExistsError): cli.main()
                self.assertEqual(1, execute.call_count)


if __name__ == '__main__': unittest.main()
