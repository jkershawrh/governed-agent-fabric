"""Behavioral tests for advisory release decisions; synthetic local evidence only."""
import unittest
from copy import deepcopy
from release_gate import evaluate_release

class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.contract={'id':'read-only-pilot','required_gates':[{'id':'quality','scope':'fresh-heldout'}, {'id':'access','scope':'live-site'}]}
        self.matrix={'generated_at':'2026-10-14T16:00:00+00:00','rows':[{'gate_id':'quality','scope':'fresh-heldout','color':'GREEN'}, {'gate_id':'access','scope':'live-site','color':'GREEN'}]}
        self.now='2026-10-14T16:01:00+00:00'
    def grade(self):
        return evaluate_release(self.contract,self.matrix,self.now)
    def test_complete_exact_scope_is_advisory_ready_never_permission(self):
        r=self.grade(); self.assertTrue(r['ready']); self.assertEqual('GREEN',r['color']); self.assertFalse(r['authorizes_execution'])
    def test_quality_failure_blocks_despite_access_pass(self):
        self.matrix['rows'][0]['color']='RED'; r=self.grade(); self.assertFalse(r['ready']); self.assertEqual('RED',r['color'])
    def test_missing_quality_is_amber(self):
        self.matrix['rows'].pop(0); self.assertEqual('AMBER',self.grade()['color'])
    def test_local_fixture_cannot_satisfy_live_gate(self):
        self.matrix['rows'][1]['scope']='local-fixture'; self.assertFalse(self.grade()['ready'])
    def test_expired_or_future_matrix_is_not_ready(self):
        for stamp in ['2026-10-14T14:00:00+00:00','2026-10-14T17:00:00+00:00']:
            self.matrix['generated_at']=stamp; self.assertFalse(self.grade()['ready'])
    def test_known_red_remains_red_even_when_snapshot_is_stale(self):
        self.matrix['generated_at']='2026-10-13T16:00:00+00:00'; self.matrix['rows'][0]['color']='RED'; self.assertEqual('RED',self.grade()['color'])
    def test_duplicate_evidence_blocks_instead_of_last_write_wins(self):
        self.matrix['rows'].append(deepcopy(self.matrix['rows'][0])); self.assertFalse(self.grade()['ready'])
    def test_empty_contract_cannot_pass_vacuously(self):
        self.contract['required_gates']=[]; self.assertFalse(self.grade()['ready'])
    def test_unknown_color_is_not_green(self):
        self.matrix['rows'][0]['color']='PASSED'; self.assertEqual('AMBER',self.grade()['color'])
    def test_duplicate_requirement_is_invalid(self):
        self.contract['required_gates'].append(deepcopy(self.contract['required_gates'][0])); self.assertFalse(self.grade()['ready'])
    def test_bad_timestamp_is_unknown(self):
        self.matrix['generated_at']='yesterday'; self.assertEqual('AMBER',self.grade()['color'])
