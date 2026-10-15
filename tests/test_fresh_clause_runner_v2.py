import copy
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from tests import test_clause_reference_v2 as fixtures
import clause_reference_v2 as refs
import clause_live_v6 as candidate
import clause_decision as clause
import workload_pipeline as pipeline
from scripts.run_clause_requirements_v2 import binding
import fresh_clause_runner_v2 as runner


class FreshStageTests(unittest.TestCase):
    def setUp(self):
        self.real_verify = runner.verify_probe
        self.fixture = fixtures.NewReferenceBoundaryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.profile = dict(self.fixture.profile, model='qwen3-4b-instruct-2507-cpu',
                            system_fingerprint='b11610-091b6a7fc')
        self.selected = {'profile': self.profile, 'receipt': {'fixture_only': True,
                         'last_finished_at': '2026-10-14T00:00:00+00:00'}}
        for p in (patch.object(runner, 'verify_probe', return_value=self.selected),
                  patch.object(runner, 'INVENTORY_ROOT', self.root),
                  patch.object(runner, 'CLAIM_ROOT', self.root/'.clause-confirmation-claims')):
            p.start(); self.addCleanup(p.stop)

    def approve_fixture(self):
        self.fixture.adoption()
        p = self.fixture.approved_pins(); p.start(); self.addCleanup(p.stop)

    def prepare(self, stage='qualification', prior=None):
        local, frozen = self.root/stage, self.root/(stage+'.json')
        runner.prepare(stage, local, frozen, self.root/'probe', prior=prior)
        return local, frozen

    def retained_report(self, local, frozen, *, wrong=False):
        bundles, record = runner.load(local, frozen, self.root/'probe')
        claim = runner.claim(local, frozen, bundles, record)
        start = datetime.fromisoformat(claim['at']) + timedelta(seconds=1)
        rows = []
        for i, bundle in enumerate(bundles):
            directory = local/'run'/('%02d' % (i+1)); directory.mkdir(parents=True)
            current = []
            for j, w in enumerate(bundle['plan']['workloads']):
                case = w['cases'][0]
                if j:
                    decision = 'irrelevant' if wrong and i == 0 else case['reference']['decision']
                    raw = {'decision': decision, 'evidence': case['input']['excerpt'] if decision == 'relevant' else None,
                           'fact': 'Texas' if decision == 'relevant' else None}
                    checked = candidate.check(case['input'], raw); answer = checked.pop('answer')
                else:
                    checked = {}; answer = clause.baseline(case['input'])
                at = start + timedelta(seconds=i*33+j)
                row = dict(case_id=case['id'], workload_id=w['id'], candidate_id=w['candidates'][0]['id'],
                    binding_sha256=pipeline.digest(binding(w)), trial=1, automatic_retries=0,
                    outcome='completed', output=answer, output_sha256=pipeline.digest(answer),
                    quality='GREEN' if answer == case['reference'] else 'RED', local_elapsed_seconds=0.1,
                    started_at=at.isoformat(), finished_at=(at+timedelta(seconds=.1)).isoformat(), **checked)
                if j:
                    row.update(model_calls=1, model_calls_attempted=1, reported_model=self.profile['model'],
                        reported_system_fingerprint=self.profile['system_fingerprint'],
                        usage={'prompt_tokens':100, 'completion_tokens':10, 'total_tokens':110})
                current.append(row)
            (directory/'frozen-bundle.json').write_text(json.dumps(bundle))
            (directory/'trials.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in current))
            rows.extend(current)
        report = dict(planned_cases=40, planned_decisions=80, visited_cases=40,
                      unrun_cases=0, unrun_decisions=0, automatic_retries=0,
                      minimum_seconds_after_completion=31, stop_reason=None, trials=rows)
        (local/'run'/'report.json').write_text(json.dumps(report))
        return bundles, report

    def test_adoption_and_complete_ordered_plans_are_required_before_freeze(self):
        with self.assertRaises(ValueError): self.prepare()
        self.assertFalse((self.root/'qualification').exists())
        self.approve_fixture(); local, frozen = self.prepare()
        bundles, record = runner.load(local, frozen, self.root/'probe')
        self.assertEqual(40, len(bundles)); self.assertFalse(record['authorizes_execution'])
        for bad in (bundles[:-1], bundles[::-1]):
            with self.assertRaises(ValueError): runner.validate_bundles('qualification', bad)
        original = (local/'bundles.json').read_bytes()
        (local/'bundles.json').write_text(json.dumps(bundles[::-1]))
        with self.assertRaises(ValueError): runner.load(local, frozen, self.root/'probe')
        (local/'bundles.json').write_bytes(original)
        with patch.object(runner, 'source_hashes', return_value={}):
            with self.assertRaises(ValueError): runner.load(local, frozen, self.root/'probe')
        with patch.object(refs, 'ADOPTION_SHA256', None):
            with self.assertRaises(ValueError): runner.load(local, frozen, self.root/'probe')

    def test_uncommitted_freeze_or_substituted_connection_cannot_claim_or_dispatch(self):
        self.approve_fixture(); local, frozen = self.prepare()
        connection = {k:v for k,v in self.profile.items() if k not in ('max_tokens','timeout_seconds')}
        connection['id'] = 'fixture'; connection['api_key_file'] = 'unused-fixture.key'
        path = self.root/'connection.json'; path.write_text(json.dumps(connection))
        with patch.object(runner, 'execute') as execute:
            with self.assertRaises(ValueError): runner.run(local, frozen, self.root/'probe', path)
            with patch.object(runner, 'require_committed'):
                with self.assertRaises(ValueError): runner.run(local, frozen, self.root/'probe', path)
        execute.assert_not_called(); self.assertFalse((local/'access-started.json').exists())

    def test_shared_claim_consumes_whole_cohort_even_without_journals(self):
        self.approve_fixture(); local, frozen = self.prepare()
        bundles, record = runner.load(local, frozen, self.root/'probe')
        runner.claim(local, frozen, bundles, record)
        (local/'access-started.json').unlink()
        with self.assertRaises(FileExistsError): runner.claim(local, frozen, bundles, record)
        with self.assertRaises(ValueError):
            runner.prepare('qualification', self.root/'second', self.root/'second.json', self.root/'probe')

    def test_all_decisions_reconstructed_and_quality_failure_is_preserved(self):
        self.approve_fixture(); local, frozen = self.prepare()
        bundles, report = self.retained_report(local, frozen, wrong=True)
        summary, retained, _ = runner.audit(local, frozen, self.root/'probe')
        self.assertFalse(summary['stage_passed']); self.assertEqual(80, summary['recorded_decisions'])
        self.assertEqual(39, summary['candidate_statistics']['model-v6']['final_correct'])
        self.assertEqual(report, retained)
        for directory in (self.root/'out1', self.root/'out2'):
            runner.write_audit(local, frozen, self.root/'probe', directory)
        for name in ('summary.json','trials.jsonl','access-started.json'):
            self.assertEqual((self.root/'out1'/name).read_bytes(), (self.root/'out2'/name).read_bytes())
        with self.assertRaises(ValueError): self.prepare('confirmation', (local, frozen))

    def test_trace_baseline_identity_usage_denominators_and_pacing_are_checked(self):
        self.approve_fixture(); local, frozen = self.prepare()
        bundles, report = self.retained_report(local, frozen)
        summary, _, _ = runner.audit(local, frozen, self.root/'probe')
        self.assertTrue(summary['stage_passed'])
        self.assertEqual(13, summary['candidate_statistics']['model-v6']['correct_review_requests'])
        for field, value in [('evidence_check', {}), ('reported_model','wrong'),
                             ('automatic_retries',1), ('output_sha256','0'*64)]:
            changed = copy.deepcopy(report); changed['trials'][1][field] = value
            with self.assertRaises(ValueError): runner.summarize(changed, bundles, 'qualification')
        for mode in ('usage','late','missing','stopped'):
            changed = copy.deepcopy(report)
            if mode == 'usage': changed['trials'][1]['usage']['total_tokens'] = True
            elif mode == 'late': changed['trials'][1]['local_elapsed_seconds'] = 41
            elif mode == 'missing': changed['trials'].pop(); changed['unrun_decisions'] = 1
            else: changed['stop_reason'] = 'mechanical-failure'
            summary = runner.summarize(changed, bundles, 'qualification')
            self.assertFalse(summary['stage_passed']); self.assertEqual(80, summary['planned_decisions'])
        changed = copy.deepcopy(report); changed['trials'][3]['started_at'] = changed['trials'][1]['finished_at']
        with self.assertRaises(ValueError): runner.summarize(changed, bundles, 'qualification')
        changed = copy.deepcopy(report); changed['trials'][0]['output'] = {'decision':'irrelevant'}
        changed['trials'][0].update(output_sha256=pipeline.digest(changed['trials'][0]['output']),quality='RED')
        with self.assertRaises(ValueError): runner.summarize(changed, bundles, 'qualification')
        (local/'run'/'01'/'trials.jsonl').write_text('')
        with self.assertRaises(ValueError): runner.audit(local, frozen, self.root/'probe')

    def test_confirmation_requires_unchanged_complete_passing_qualification(self):
        self.approve_fixture()
        with self.assertRaises(ValueError): self.prepare('confirmation')
        local, frozen = self.prepare()
        with self.assertRaises((ValueError, FileNotFoundError)): self.prepare('confirmation', (local, frozen))
        self.retained_report(local, frozen)
        confirmation, confirm_freeze = self.prepare('confirmation', (local, frozen))
        bundles, record = runner.load(confirmation, confirm_freeze, self.root/'probe')
        self.assertEqual('confirmation', record['stage']); self.assertEqual(40,len(bundles))
        self.assertFalse((confirmation/'access-started.json').exists())
        with patch.object(runner, 'source_hashes', return_value={}):
            with self.assertRaises(ValueError): runner.load(confirmation, confirm_freeze, self.root/'probe')

    def test_serial_execution_continues_quality_errors_but_stops_bad_usage(self):
        self.approve_fixture(); local, frozen = self.prepare()
        bundles, report = self.retained_report(local, frozen, wrong=True)
        results = [{'trials':report['trials'][i:i+2], 'cells':[]} for i in range(0,80,2)]
        for bad_usage in (False, True):
            current = copy.deepcopy(results)
            if bad_usage: current[0]['trials'][1]['usage']['completion_tokens'] = 129
            with patch.object(pipeline, 'run', side_effect=current) as worker, patch('time.sleep'):
                result = runner.execute(bundles, self.root/('execution-'+str(bad_usage)),
                    validator=lambda b:runner.validate_bundles('qualification',b),
                    decision_validator=runner.mechanical_result)
            self.assertEqual(1 if bad_usage else 40, worker.call_count)
            self.assertEqual(78 if bad_usage else 0, result['unrun_decisions'])
            self.assertEqual(bad_usage, result['stop_reason'] is not None)

    def test_historical_probe_reproduction_preserves_original_writer_bytes(self):
        # Only old exposed diagnostic results, never the fresh eighty inputs.
        base = runner.ROOT/'evidence/clause-probe-v6/results'
        result = {'summary':json.loads((base/'summary.json').read_text()),
                  'marker':json.loads((base/'diagnostic-started.json').read_text()),
                  'report':{'trials':[json.loads(s) for s in (base/'trials.jsonl').read_text().splitlines()]},
                  'profile':self.profile}
        root = self.root/'probe-fixture'; root.mkdir()
        pins = dict(runner.PROBE_PINS)
        for name in set(pipeline.sources()) | set(pins):
            dest = root/name; dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(runner.ROOT/name,dest)
        frozen = json.loads((root/runner.PROBE_FREEZE).read_text())
        frozen['profile_sha256'] = pipeline.digest(self.profile)
        (root/runner.PROBE_FREEZE).write_bytes(runner.encoded(frozen))
        pins[runner.PROBE_FREEZE] = runner.file_hash(root/runner.PROBE_FREEZE)
        with patch.object(runner,'ROOT',root), patch.object(runner,'PROBE_PINS',pins), \
             patch.object(runner,'_audit_frozen_probe',return_value=result):
            self.assertEqual(self.profile,self.real_verify(self.root/'unused')['profile'])
            result['report']['trials'][0]['quality'] = 'tampered'
            with self.assertRaises(ValueError): self.real_verify(self.root/'unused')

    def test_commit_gate_checks_freeze_and_each_source_in_head(self):
        repo = self.root/'git-fixture'; repo.mkdir()
        subprocess.run(['git','init','-q',str(repo)],check=True)
        source = repo/'source.py'; source.write_text('fixture = True\n')
        frozen = repo/'freeze.json'; frozen.write_text('{}\n')
        record = {'source_sha256':{'source.py':runner.file_hash(source)}}
        with patch.object(runner,'ROOT',repo):
            with self.assertRaises(ValueError): runner.require_committed(frozen,record)
            subprocess.run(['git','add','source.py','freeze.json'],cwd=repo,check=True)
            subprocess.run(['git','-c','user.name=Fixture','-c','user.email=fixture@example.test',
                            '-c','commit.gpgsign=false','commit','-qm','Authored fixture'],cwd=repo,check=True)
            runner.require_committed(frozen,record)
            frozen.write_text('{"changed":true}\n')
            with self.assertRaises(ValueError): runner.require_committed(frozen,record)

    def test_unreported_extra_worker_journal_cannot_disappear(self):
        self.approve_fixture(); local, frozen = self.prepare()
        self.retained_report(local, frozen)
        extra = local/'run'/'41'; extra.mkdir()
        (extra/'trials.jsonl').write_text('{"unreported_attempt":true}\n')
        with self.assertRaises(ValueError): runner.audit(local,frozen,self.root/'probe')

    def test_valid_connection_dispatches_once_after_claim_with_no_resume(self):
        self.profile['id'] = 'fixture-evidence-128'
        self.approve_fixture(); local, frozen = self.prepare()
        connection = {k:self.profile[k] for k in ('api_base','model','system_fingerprint')}
        connection.update(id='fixture',api_key_file=str(self.root/'never-read.key'))
        path = self.root/'connection.json'; path.write_text(json.dumps(connection))
        def dispatch(*args, **kwargs):
            self.assertTrue((local/'access-started.json').exists())
            self.assertTrue(list(runner.CLAIM_ROOT.glob('*.json')))
            return {'stop_reason':None}
        with patch.object(runner,'require_committed'), patch('proxy_inference.credentials'), \
             patch.dict(os.environ), patch.object(runner,'execute',side_effect=dispatch) as execute:
            runner.run(local,frozen,self.root/'probe',path)
            with self.assertRaises(ValueError): runner.run(local,frozen,self.root/'probe',path)
        self.assertEqual(1,execute.call_count)


if __name__ == '__main__': unittest.main()
