"""Tests for evaluation_card: pass-and-k metrics, Wilson intervals, the construct
gate, evidence labels, judge-basis surfacing and tamper detection in both modes."""
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import evaluation_card
from evaluation_card import (check_card, check_pilot_card, derive_card, derive_pilot_card,
                             digest, wilson)
from portable_workflow import make_packet

CONSTRUCT = {
    'workload': 'access-triage-test',
    'statement': 'Capability to classify bounded operational snapshots under the frozen access-triage rubric without policy authority.',
    'metric': 'Exact-output GREEN grade per case against frozen references within the declared deadline, reported as single-attempt rate, pass@k and pass-and-k over cases.',
    'gaming_analysis': 'A replay table keyed to input digest could pass without classification capability, so evidence labels separate LIVE from REHEARSAL and the deterministic baseline is reported where present.',
}


def trial(case_id, number, quality, outcome='completed', mode='replay', elapsed=0.25):
    return {'workload_id': 'w1', 'candidate_id': 'c1', 'case_id': case_id, 'trial': number,
            'outcome': outcome, 'quality': quality, 'execution_mode': mode,
            'local_elapsed_seconds': elapsed, 'binding_sha256': '0' * 64, 'model_calls': 0}


def build_bundle(trials_per_case, cases):
    plan = {'id': 'card-test-suite', 'split': 'development',
            'workloads': [{'id': 'w1', 'adapter': 'replay', 'procedure_revision': 'test-procedure-v1',
                           'budgets': {'trials': trials_per_case, 'deadline_seconds': 60},
                           'candidates': [{'id': 'c1', 'kind': 'recorded-model', 'profile': {'model': 'recorded'}}],
                           'cases': [{'id': case, 'origin': 'synthetic'} for case in cases]}]}
    return {'schema_version': 'folsom.workload-pipeline/v1', 'plan': plan, 'plan_sha256': digest(plan),
            'source_sha256_by_file': {}, 'authorizes_execution': False}


def build_report(bundle, trials, color='AMBER'):
    return {'schema_version': 'folsom.workload-pipeline/v1', 'plan_id': bundle['plan']['id'],
            'plan_sha256': bundle['plan_sha256'], 'split': bundle['plan']['split'], 'trials': trials,
            'cells': [{'workload_id': 'w1', 'candidate_id': 'c1', 'binding': {}, 'binding_sha256': '0' * 64,
                       'gates': {'contract': 'GREEN', 'quality': 'AMBER'}, 'color': 'AMBER', 'eligible': False,
                       'case_count': len({t['case_id'] for t in trials}), 'trial_count': len(trials),
                       'scope': 'synthetic test cohort'}],
            'color': color, 'boundary': 'bounded synthetic test execution', 'authorizes_execution': False}


# The paper's illustrative cohort (Figure 7): four tasks, five runs each.
FIGURE_SEVEN = [('A', 5), ('B', 3), ('C', 1), ('D', 0)]


def figure_seven_fixtures():
    trials = []
    for case_id, greens in FIGURE_SEVEN:
        for number in range(1, 6):
            trials.append(trial(case_id, number, 'GREEN' if number <= greens else 'RED'))
    bundle = build_bundle(5, [case for case, _ in FIGURE_SEVEN])
    return bundle, build_report(bundle, trials)


class TestWilson(unittest.TestCase):
    def test_interval_contains_point_estimate_and_shrinks_with_n(self):
        wide = wilson(9, 20)
        narrow = wilson(90, 200)
        for low, high in (wide, narrow):
            self.assertLessEqual(low, high)
        self.assertLessEqual(wide[0], 0.45)
        self.assertGreaterEqual(wide[1], 0.45)
        self.assertLess(narrow[1] - narrow[0], wide[1] - wide[0])

    def test_rejects_invalid_denominators(self):
        with self.assertRaises(ValueError):
            wilson(1, 0)
        with self.assertRaises(ValueError):
            wilson(2, 1)


class TestPipelineCard(unittest.TestCase):
    def setUp(self):
        self.bundle, self.report = figure_seven_fixtures()
        self.card = derive_card(self.bundle, self.report, CONSTRUCT)

    def test_paper_figure_seven_rates(self):
        system = self.card['systems'][0]
        self.assertEqual(system['single_attempt_rate']['value'], 0.45)
        self.assertEqual(system['pass_at_k']['value'], 0.75)
        self.assertEqual(system['pass_all_k']['value'], 0.25)
        self.assertEqual(system['pass_all_k']['k'], 5)
        self.assertEqual(system['repetition'], {'trials_per_case': 5, 'case_count': 4,
                                                'total_trials': 20, 'incomplete_trials': 0})
        self.assertTrue(system['reliability_claimable'])
        self.assertEqual(self.card['verdict'], {'color': 'AMBER', 'authorizes_execution': False})

    def test_card_validates_against_schema_and_carries_digest(self):
        evaluation_card.validate_card(self.card)
        body = {key: value for key, value in self.card.items() if key != 'card_sha256'}
        self.assertEqual(self.card['card_sha256'], digest(body))

    def test_check_roundtrip_and_tamper_detection(self):
        check_card(self.card, self.bundle, self.report, CONSTRUCT)
        tampered = json.loads(json.dumps(self.card))
        tampered['systems'][0]['pass_all_k']['value'] = 1.0
        with self.assertRaises(ValueError):
            check_card(tampered, self.bundle, self.report, CONSTRUCT)

    def test_evidence_labels(self):
        self.assertEqual(self.card['systems'][0]['evidence_label'], 'REHEARSAL')
        trials = [trial('A', 1, 'GREEN', mode='local-deterministic'),
                  trial('A', 2, 'GREEN', mode='local-deterministic')]
        bundle = build_bundle(2, ['A'])
        card = derive_card(bundle, build_report(bundle, trials), CONSTRUCT)
        self.assertEqual(card['systems'][0]['evidence_label'], 'OFFLINE')
        mixed = [trial('A', 1, 'GREEN', mode='replay'), trial('A', 2, 'GREEN', mode='local-deterministic')]
        card = derive_card(bundle, build_report(bundle, mixed), CONSTRUCT)
        self.assertEqual(card['systems'][0]['evidence_label'], 'MIXED')

    def test_single_run_cannot_claim_reliability(self):
        trials = [trial('A', 1, 'GREEN'), trial('B', 1, 'RED')]
        bundle = build_bundle(1, ['A', 'B'])
        card = derive_card(bundle, build_report(bundle, trials), CONSTRUCT)
        system = card['systems'][0]
        self.assertFalse(system['reliability_claimable'])
        self.assertEqual(system['pass_at_k']['value'], system['pass_all_k']['value'])
        self.assertIn('k=1', system['reliability_note'])

    def test_incomplete_trials_block_reliability(self):
        trials = [trial('A', 1, 'GREEN'), trial('A', 2, 'RED', outcome='deadline_exceeded')]
        bundle = build_bundle(2, ['A'])
        card = derive_card(bundle, build_report(bundle, trials), CONSTRUCT)
        system = card['systems'][0]
        self.assertFalse(system['reliability_claimable'])
        self.assertEqual(system['repetition']['incomplete_trials'], 1)
        self.assertIn('Incomplete trials', system['reliability_note'])

    def test_construct_gate_refuses_missing_or_thin_statements(self):
        with self.assertRaises(ValueError):
            derive_card(self.bundle, self.report, None)
        with self.assertRaises(ValueError):
            derive_card(self.bundle, self.report,
                        {'statement': 'short', 'metric': 'accuracy', 'gaming_analysis': 'none'})
        with self.assertRaises(ValueError):
            derive_card(self.bundle, self.report,
                        {'statement': 'A substantive construct statement of meaningful length.',
                         'metric': 'Exact-output GREEN grade per case against frozen references.',
                         'gaming_analysis': ''})

    def test_judge_basis_surfaced_when_model_review_grades(self):
        trials = [trial('A', 1, 'GREEN'), trial('A', 2, 'GREEN')]
        trials[0]['quality_basis'] = 'Owner-adopted independent-context model review; no human legal validation'
        bundle = build_bundle(2, ['A'])
        card = derive_card(bundle, build_report(bundle, trials), CONSTRUCT)
        self.assertIn('Owner-adopted independent-context model review; no human legal validation',
                      card['uncertainty']['grading_basis'])
        self.assertIn('judge error is not quantified', card['uncertainty']['notes'])

    def test_report_bundle_binding_enforced(self):
        other = build_bundle(5, ['A', 'B', 'C', 'E'])
        with self.assertRaises(ValueError):
            derive_card(other, self.report, CONSTRUCT)


PILOT_CASES = ('W', 'X', 'Y', 'Z')
PILOT_LEVELS = (1, 2)


def build_pilot_inputs(accepted_levels_by_case, failing_cases=()):
    protocol = {'task_kind': 'document-intake', 'rubric_revision': 'test-rubric-v1',
                'environment': 'portable-document-pilot/v2', 'input_unit': 'characters',
                'sensitivities': ['public'], 'procedure_sha256': 'd' * 64,
                'case_manifest': {case: {'input_sha256': 'a' * 64, 'reference_sha256': 'b' * 64,
                                         'input_size': 120} for case in PILOT_CASES},
                'load_levels': list(PILOT_LEVELS), 'load_semantics': 'client_in_flight',
                'deadline_ms': 30000, 'required_correct_per_load': 12}
    rows = []
    for level in PILOT_LEVELS:
        for index, case in enumerate(PILOT_CASES):
            failed = case in failing_cases
            rows.append({'case_id': case, 'concurrency': level,
                         'input_sha256': 'a' * 64, 'reference_sha256': 'b' * 64,
                         'latency_ms': 0 if failed else 120 + index,
                         'accepted': (not failed) and level in accepted_levels_by_case[case],
                         'status': 'error' if failed else 'completed',
                         'model_calls': 0 if failed else 1, 'output_sha256': 'e' * 64,
                         'batch_id': 'load-%d-batch-%d' % (level, index // level),
                         'started_ns': 1000, 'ended_ns': 2000})
    receipt = {'schema_version': 'workload-measurement/v1', 'profile': {'id': 'test-profile'},
               'protocol': protocol, 'rows': rows,
               'provenance': {'source_id': 'governed-agent-fabric', 'source_revision': 'test'}}
    key = Ed25519PrivateKey.generate()
    packet, trust = make_packet(receipt, key, datetime.now(timezone.utc), 'test-record-1')
    freeze = {'schema_version': 'portable-workflow-freeze/v1', 'freeze_sha256': 'c' * 64,
              'profile': {'id': 'test-profile'}, 'protocol': protocol,
              'cases': {'qualification': [{'id': case} for case in PILOT_CASES]}}
    baseline = [{'case_id': case, 'correct': case in ('W', 'X'), 'answer': {}} for case in PILOT_CASES]
    return freeze, packet, trust, baseline


class TestPilotCard(unittest.TestCase):
    def setUp(self):
        accepted = {'W': {1, 2}, 'X': {1}, 'Y': {2}, 'Z': set()}
        self.freeze, self.packet, self.trust, self.baseline = build_pilot_inputs(accepted, failing_cases=('Z',))
        self.card = derive_pilot_card(self.freeze, self.packet, self.trust, CONSTRUCT, baseline=self.baseline)

    def test_rates_and_repetition(self):
        system = self.card['systems'][0]
        self.assertEqual(system['repetition'], {'trials_per_case': 2, 'case_count': 4,
                                                'total_trials': 8, 'incomplete_trials': 2})
        self.assertEqual(system['single_attempt_rate']['value'], 0.5)
        self.assertEqual(system['pass_at_k']['value'], 0.75)
        self.assertEqual(system['pass_all_k']['value'], 0.25)
        self.assertFalse(system['reliability_claimable'])
        self.assertEqual(system['evidence_label'], 'LIVE')
        self.assertEqual(system['baseline_comparison'], {'passed': 2, 'total': 4,
                                                          'note': 'Deterministic lexical baseline on the same frozen cases; not a capability equivalent.'})
        self.assertEqual(system['performance']['model_calls'], 6)
        self.assertEqual(self.card['verdict'], {'quality': 'failed', 'authorizes_execution': False})

    def test_all_passing_pilot_claims_reliability(self):
        accepted = {case: {1, 2} for case in PILOT_CASES}
        freeze, packet, trust, baseline = build_pilot_inputs(accepted)
        card = derive_pilot_card(freeze, packet, trust, CONSTRUCT, baseline=baseline)
        system = card['systems'][0]
        self.assertEqual(system['pass_all_k']['value'], 1.0)
        self.assertTrue(system['reliability_claimable'])
        self.assertEqual(card['verdict']['quality'], 'passed')

    def test_tampered_record_fails_signature_verification(self):
        tampered = json.loads(json.dumps(self.packet))
        tampered['record']['quality'] = 'passed'
        with self.assertRaises(ValueError):
            derive_pilot_card(self.freeze, tampered, self.trust, CONSTRUCT)

    def test_untrusted_issuer_rejected(self):
        with self.assertRaises(ValueError):
            derive_pilot_card(self.freeze, self.packet, {'unknown-issuer': 'ab' * 32}, CONSTRUCT)

    def test_check_roundtrip(self):
        check_pilot_card(self.card, self.freeze, self.packet, self.trust, CONSTRUCT, baseline=self.baseline)
        tampered = json.loads(json.dumps(self.card))
        tampered['systems'][0]['pass_at_k']['value'] = 1.0
        with self.assertRaises(ValueError):
            check_pilot_card(tampered, self.freeze, self.packet, self.trust, CONSTRUCT, baseline=self.baseline)

    def test_card_validates_against_schema(self):
        evaluation_card.validate_card(self.card)


if __name__ == '__main__':
    unittest.main()
