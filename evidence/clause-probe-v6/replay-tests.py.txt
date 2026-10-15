import copy
import json
import tempfile
import shutil
from pathlib import Path
import unittest
from unittest.mock import patch

import clause_probe_v6 as probe
import clause_live_v6 as live
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v3 as development


class RelationshipProbeTests(unittest.TestCase):
    def setUp(self):
        self.profile = {'id': 'test-v6', 'api_base': 'https://example.test/v1',
                        'model': 'qwen3-4b-instruct-2507-cpu',
                        'system_fingerprint': 'b11610-091b6a7fc',
                        'max_tokens': 128, 'timeout_seconds': 30}

    def report(self, bundles):
        source = Path('evidence/clause-evidence-v5/probe-results/trials.jsonl')
        original = [json.loads(s) for s in source.read_text().splitlines()]
        rows = []
        for index, bundle in enumerate(bundles):
            for j, workload in enumerate(bundle['plan']['workloads']):
                row = copy.deepcopy(original[2*index+j])
                row.update(workload_id=workload['id'], candidate_id=workload['candidates'][0]['id'],
                           binding_sha256=pipeline.digest(development.binding(workload)))
                if j:
                    result = live.check(workload['cases'][0]['input'], row['model_evidence'])
                    answer = result.pop('answer')
                    row.update(result, output=answer, output_sha256=pipeline.digest(answer))
                    row['quality'] = 'GREEN' if answer == workload['cases'][0]['reference'] else 'RED'
                rows.append(row)
        return {'trials': rows, 'planned_cases': 9, 'planned_decisions': 18,
                'visited_cases': 9, 'unrun_decisions': 0, 'stop_reason': None}

    def test_freeze_roundtrip_refuses_modified_bundle_profile_and_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); local = root/'local'; freeze = root/'freeze.json'
            record = probe.prepare(self.profile, local, freeze)
            bundles = probe.load(local, freeze)
            self.assertEqual(9, len(bundles))
            self.assertEqual(9, record['planned_model_calls'])
            self.assertEqual(9, record['planned_baseline_decisions'])
            self.assertEqual(0, record['new_v2_candidate_calls'])
            self.assertFalse(record['authorizes_execution'])
            raw = (local/'bundles.json').read_bytes()
            changed = copy.deepcopy(bundles); changed[0]['plan']['workloads'][1]['candidates'][0]['profile']['model']='changed'
            (local/'bundles.json').write_text(json.dumps(changed))
            with self.assertRaises(ValueError): probe.load(local, freeze)
            (local/'bundles.json').write_bytes(raw)
            with patch.object(probe, 'source_hashes', return_value={}):
                with self.assertRaises(ValueError): probe.load(local, freeze)
            with self.assertRaises(FileExistsError): probe.prepare(self.profile, local, freeze)

    def test_failed_or_changed_replay_prerequisite_refuses_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(probe, 'verify_replay', side_effect=ValueError('Replay prerequisite changed')):
                with self.assertRaises(ValueError): probe.prepare(self.profile, root/'local', root/'freeze')
            self.assertFalse((root/'local').exists())

    def test_atomic_claim_consumes_freeze_across_zero_journal_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); a=root/'a'; b=root/'b'; a.mkdir(); b.mkdir()
            frozen=root/'freeze'; frozen.write_text('unit-test freeze')
            with patch.object(probe, 'CLAIM_ROOT', root/'claims'):
                first=probe.claim(a,frozen)
                self.assertEqual(first,json.loads((a/'diagnostic-started.json').read_text()))
                with self.assertRaises(FileExistsError): probe.claim(b,frozen)
                self.assertFalse((b/'diagnostic-started.json').exists())

    def test_replay_cannot_replace_one_case_with_a_duplicate_and_rehash(self):
        folder=probe.ROOT/'evidence/clause-evidence-v6'
        summary=json.loads((folder/'replay-summary.json').read_text())
        rows=json.loads((folder/'replay-results.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); target=root/'evidence/clause-evidence-v6'; target.mkdir(parents=True)
            for name in {**summary['source_sha256'], **summary['input_file_sha256']}:
                dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(probe.ROOT/name,dest)
            rows[1]=copy.deepcopy(rows[0]);summary['rows_sha256']=pipeline.digest(rows)
            (target/'replay-summary.json').write_text(json.dumps(summary))
            (target/'replay-results.json').write_text(json.dumps(rows))
            with patch.object(probe,'ROOT',root):
                with self.assertRaises(ValueError):probe.verify_replay()

    def test_all_case_audit_recomputes_baseline_and_v6_trace(self):
        bundles = development.bundles_for('probe', self.profile, implementation=live)
        report = self.report(bundles)
        self.assertTrue(probe.summarize(report, bundles)['stage_passed'])
        changed = copy.deepcopy(report)
        changed['trials'][0]['output'] = {'decision':'needs_review'}
        changed['trials'][0]['output_sha256'] = pipeline.digest(changed['trials'][0]['output'])
        changed['trials'][0]['quality'] = 'GREEN' if changed['trials'][0]['output']==bundles[0]['plan']['workloads'][0]['cases'][0]['reference'] else 'RED'
        with self.assertRaisesRegex(ValueError,'baseline'): probe.summarize(changed,bundles)
        changed = copy.deepcopy(report)
        changed['trials'][1]['evidence_check']['source_recovery_support'] = [{'invented':True}]
        with self.assertRaises(ValueError): probe.summarize(changed,bundles)

    def test_wrong_missing_late_and_stopped_outcomes_do_not_pass(self):
        bundles=development.bundles_for('probe', self.profile, implementation=live)
        original=self.report(bundles)
        for mode in ('wrong','missing','late','stopped','planned'):
            changed=copy.deepcopy(original)
            row=changed['trials'][-1]
            if mode=='wrong':
                result=live.check(bundles[-1]['plan']['workloads'][1]['cases'][0]['input'], {'decision':'irrelevant','evidence':None,'fact':None})
                answer=result.pop('answer');row.update(result,output=answer,output_sha256=pipeline.digest(answer),quality='RED')
            elif mode=='missing':changed['trials'].pop();changed['unrun_decisions']=1
            elif mode=='late':row['local_elapsed_seconds']=41
            elif mode=='stopped':changed['stop_reason']='mechanical-failure'
            else:changed['planned_decisions']=17
            if mode=='planned':
                with self.assertRaises(ValueError):probe.summarize(changed,bundles)
            else:self.assertFalse(probe.summarize(changed,bundles)['stage_passed'])


if __name__=='__main__': unittest.main()
