"""Prospective extraction and construction tests; synthetic fixtures only, never live data."""
import copy
import hashlib
import json
import unittest

import operational_reference_v1 as constructor


def evaluation(**overrides):
    row = {'id': 100, 'run_id': 'run-1', 'stage_id': 'stage-1', 'outcome': 'fail',
           'failure_class': 'pods_crashlooping', 'message': 'Back-off restarting failed container',
           'evaluated_at': '2026-06-01T10:00:00+00:00', 'lab_code': 'lab-alpha',
           'cluster_name': 'cl-1', 'human_confirmed': False, 'human_corrected_class': None,
           'human_notes': None, 'sub_class': None, 'source_event_id': 900}
    row.update(overrides)
    return row


def source_event(**overrides):
    row = {'id': 900, 'source_system': 'controller', 'source_instance': 'https://controller.example',
           'source_event_id': 'e-1', 'evidence_hash': 'a' * 64, 'outcome': 'failed', 'state': 'error',
           'job_id': 5000, 'controller_url': 'https://controller.example', 'job_url': 'https://controller.example/#/jobs/5000',
           'task': 'Deploy cluster', 'play': 'main', 'role': 'cluster', 'guid': 'g-1',
           'catalog_item': 'ocp4-cluster', 'stage': 'provision', 'action': 'create',
           'provider': 'babylon', 'cluster': 'cl-1', 'failure_class': 'pods_crashlooping',
           'normalized_error': 'Back-off restarting failed container crash in pod x',
           'raw_evidence': 'SECRET-TOKEN-abc123 raw body', 'occurred_at': '2026-06-01T09:59:00+00:00',
           'first_seen_at': '2026-06-01T09:59:00+00:00', 'last_seen_at': '2026-06-01T09:59:30+00:00',
           'claimed_at': None, 'claim_expires_at': None, 'diagnosed_at': None, 'reviewed_at': None}
    row.update(overrides)
    return row


def investigation(**overrides):
    row = {'id': 7, 'job_id': 5000, 'lab_code': 'lab-alpha', 'cluster': 'cl-1', 'namespace': 'ns-1',
           'failure_class': 'pods_crashlooping', 'trigger_type': 'automatic', 'status': 'complete',
           'triggering_eval_id': None, 'analysis': 'Container crash loop caused by misconfigured probe.',
           'tool_calls': [], 'iterations': 2, 'model_used': 'granite-3-2-8b-instruct',
           'cost_estimate': 0.01, 'root_cause': 'Misconfigured liveness probe causing restart loop.',
           'remediation_suggestion': 'Correct the liveness probe configuration.',
           'codebase_link': None, 'trust_dimensions': {}, 'resolved_by_id': None, 'error': None,
           'fallback': False, 'created_at': '2026-06-01T10:05:00+00:00', 'started_at': '2026-06-01T10:05:00+00:00',
           'completed_at': '2026-06-01T10:12:00+00:00', 'diagnosis_version': 'v1',
           'evidence_hash': 'b' * 64, 'review_state': None, 'reviewed_by': None, 'reviewed_at': None,
           'knowledge_match': None}
    row.update(overrides)
    return row


def resolution(**overrides):
    row = {'id': 42, 'lab_code': 'lab-alpha', 'cluster': 'cl-1', 'failure_class': 'pods_crashlooping',
           'failing_eval_id': 100, 'resolved_eval_id': None, 'remediation_id': None,
           'resolution_type': 'probe_corrected', 'resolved_by': 'operator-1',
           'resolution_action': 'Corrected the liveness probe configuration',
           'detected_at': '2026-06-01T10:00:00+00:00', 'resolved_at': '2026-06-01T11:00:00+00:00',
           'ttr_seconds': 3600, 'audit_evidence': 'change-record-9'}
    row.update(overrides)
    return row


class ConstructionTests(unittest.TestCase):
    def test_case_input_uses_only_permitted_fields_and_cuts_at_detection_time(self):
        case = constructor.construct_case(evaluation(), [source_event()], '2026-06-01T10:00:00+00:00')
        self.assertIsNotNone(case)
        self.assertTrue(set(case['input']) <= set(constructor.INPUT_FIELDS) | {'detection_time', 'evidence_events'})
        for event in case['input']['evidence_events']:
            self.assertTrue(set(event) <= set(constructor.INPUT_FIELDS))
        self.assertNotIn('raw_evidence', json.dumps(case))
        self.assertNotIn('SECRET-TOKEN', json.dumps(case))
        late = source_event(occurred_at='2026-06-01T10:30:00+00:00')
        self.assertIsNone(constructor.construct_case(evaluation(), [late], '2026-06-01T10:00:00+00:00'))

    def test_unorderable_or_unjoinable_evidence_is_rejected(self):
        bad_time = source_event(occurred_at='not-a-time')
        self.assertIsNone(constructor.construct_case(evaluation(), [bad_time], '2026-06-01T10:00:00+00:00'))
        self.assertIsNone(constructor.construct_case(evaluation(), [], '2026-06-01T10:00:00+00:00'))

    def test_lineage_uniqueness_is_enforced(self):
        rows = [evaluation(), evaluation(id=101)]
        built = constructor.build_corpuses({'evaluations': rows, 'source_events': [source_event()],
                                            'investigations': [], 'resolutions': []})
        self.assertEqual(1, len(built['cases']))
        self.assertIn('duplicate lineage', json.dumps(built['rejections']))

    def test_stratum_assignment_requires_corroboration_or_records_weakness(self):
        strong = constructor.construct_reference(investigation(), resolution())
        self.assertEqual('corroborated', strong['stratum'])
        weak = constructor.construct_reference(investigation(), resolution(resolution_type='namespace_recycled'))
        self.assertEqual('resolution-verified', weak['stratum'])
        self.assertIn('disposal', weak['provenance']['note'])
        none = constructor.construct_reference(investigation(), None)
        self.assertEqual('unresolved', none['stratum'])
        self.assertEqual('unknown', none['reference']['assessment'])

    def test_reference_schema_matches_label_machinery(self):
        reference = constructor.construct_reference(investigation(), resolution())
        for key in ('assessment', 'critical_evidence_ids', 'acceptable_next_actions', 'material_unknowns', 'rationale'):
            self.assertIn(key, reference['reference'])
        self.assertNotIn('resolution', json.dumps(reference['reference']))

    def test_resolution_facts_never_enter_model_facing_input(self):
        case = constructor.construct_case(evaluation(), [source_event()], '2026-06-01T10:00:00+00:00')
        corpus = constructor.build_corpuses({'evaluations': [evaluation()], 'source_events': [source_event()],
                                             'investigations': [investigation()], 'resolutions': [resolution()]})
        model_facing = json.dumps([c['input'] for c in corpus['cases']])
        for banned in ('resolved_at', 'ttr_seconds', 'resolution_action', 'root_cause', 'remediation'):
            self.assertNotIn(banned, model_facing)
        self.assertIn('resolution_action', json.dumps(corpus['references']))

    def test_cohorts_are_incident_and_time_disjoint(self):
        rows = {'evaluations': [], 'source_events': [], 'investigations': [], 'resolutions': []}
        for index in range(8):
            day = f'2026-06-0{index + 1}'
            rows['evaluations'].append(evaluation(id=200 + index, source_event_id=900 + index,
                                                  lab_code=f'lab-{index}', evaluated_at=day + 'T10:00:00+00:00'))
            rows['source_events'].append(source_event(id=900 + index, job_id=6000 + index, occurred_at=day + 'T09:00:00+00:00'))
        corpus = constructor.build_corpuses(rows)
        split = constructor.split_cohorts(corpus, development_days=4)
        dev_labs = {c['lineage']['lab_code'] for c in split['development']}
        fresh_labs = {c['lineage']['lab_code'] for c in split['fresh']}
        self.assertFalse(dev_labs & fresh_labs)
        dev_times = [c['lineage']['detected_at'] for c in split['development']]
        fresh_times = [c['lineage']['detected_at'] for c in split['fresh']]
        self.assertTrue(max(dev_times) < min(fresh_times))
        with self.assertRaises(ValueError):
            constructor.split_cohorts(corpus, development_days=8)

    def test_construction_is_deterministic_and_secret_free(self):
        rows = {'evaluations': [evaluation()], 'source_events': [source_event()],
                'investigations': [investigation()], 'resolutions': [resolution()]}
        first = constructor.build_corpuses(copy.deepcopy(rows))
        second = constructor.build_corpuses(copy.deepcopy(rows))
        self.assertEqual(hashlib.sha256(json.dumps(first, sort_keys=True).encode()).hexdigest(),
                         hashlib.sha256(json.dumps(second, sort_keys=True).encode()).hexdigest())
        for case in first['cases']:
            constructor.scan_for_secrets(json.dumps(case))
        with self.assertRaises(ValueError):
            constructor.scan_for_secrets(json.dumps({'input': {'normalized_error': 'token sk-ABCDEF1234567890abcdef'}}))

    def test_complete_investigation_without_root_cause_uses_analysis_boundary(self):
        thin = investigation(root_cause=None, status='complete')
        reference = constructor.construct_reference(thin, None)
        self.assertEqual('unresolved', reference['stratum'])
        self.assertIn('analysis-only', json.dumps(reference['provenance']))
        errored = investigation(status='error', error='tool failure')
        self.assertIsNone(constructor.construct_reference(errored, resolution()))


if __name__ == '__main__':
    unittest.main()
