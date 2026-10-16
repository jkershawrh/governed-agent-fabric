"""Prospective Cascade extraction and construction tests; synthetic fixtures only, never live data."""
import copy
import hashlib
import json
import unittest

import cascade_reference_v1 as constructor


def input_event(**overrides):
    row = {'schema_version': 1, 'event_type': 'input', 'timestamp': '2026-09-08T01:45:36.631087+00:00',
           'signal_id': '11111111-1111-4111-8111-111111111111', 'signal_hash': 'a' * 64,
           'survived_nano': True,
           'nano_decisions': [{'agent_name': 'deduplicate', 'outcome': 'dedupe', 'confidence': 1.0,
                               'classification': ''}],
           'signal': {'cluster': '', 'namespace': 'ns-1', 'severity': 'info',
                      'signal_id': '11111111-1111-4111-8111-111111111111', 'signal_type': 'pod_failed',
                      'source': 'pod-x',
                      'content': {'message': 'synthetic pod failed message', 'name': 'pod-x',
                                  'namespace': 'ns-1', 'node': 'node-1', 'phase': 'Failed', 'reason': '',
                                  'resource_kind': '', 'restarts': 0,
                                  'timestamp': '2026-09-08T01:45:30Z', 'type': 'pod'},
                      'labels': {'domain': 'kubernetes'}}}
    row.update(overrides)
    return row


def comparison_event(**overrides):
    semantic = {'backend': 'semantic', 'classifier_id': 'cascade-classification', 'label': 'routine_noise',
                'confidence': 0.06, 'margin': 0.06, 'latency_ms': 4.4, 'status': 'ok', 'error': '',
                'error_code': '', 'model_revision': 'c5f5' * 10,
                'taxonomy_revision': 'cascade-classification-anchors-v8-signal-derived',
                'prompt_revision': '', 'tokenizer_revision': '', 'ranked': [],
                'authoritative_backend': '', 'fallback_used': False}
    generative = {'backend': 'generative', 'classifier_id': '', 'label': 'routine_noise', 'confidence': None,
                  'margin': None, 'latency_ms': 2502.9, 'status': 'ok', 'error': '', 'error_code': '',
                  'model_revision': 'granite-2b-cpu', 'taxonomy_revision': '',
                  'prompt_revision': 'e' * 64, 'tokenizer_revision': '', 'ranked': [],
                  'authoritative_backend': '', 'fallback_used': False}
    row = {'schema_version': 1, 'event_type': 'comparison', 'timestamp': '2026-09-08T01:45:39.225017+00:00',
           'signal_id': '11111111-1111-4111-8111-111111111111', 'signal_hash': 'a' * 64,
           'serializer_revision': 'cascade-classifier-text-v2', 'input_hash': 'b' * 64, 'mode': 'hybrid',
           'agreement': True, 'authoritative_backend': 'generative', 'final_label': 'routine_noise',
           'fallback_used': True, 'semantic': semantic, 'generative': generative,
           'signal': {'_queue_bytes': 698, 'content': {'message': 'synthetic'}, 'namespace': 'ns-1',
                      'severity': 'medium', 'signal_id': '11111111-1111-4111-8111-111111111111',
                      'signal_type': 'pod_failed'}}
    row.update(overrides)
    return row


def instance_rows(**overrides):
    rows = {'instance': 'cascade-k8s', 'generation': 'synthetic-generation-1',
            'quarantined_types': {}, 'sampling': {'shadow_sample_rate': 0.05},
            'inputs': [input_event()], 'comparisons': [comparison_event()]}
    rows.update(overrides)
    return rows


def thin_volumes():
    return {'pod_failed': {'dual': 5, 'agree': 5}}


def full_volumes():
    return {'pod_failed': {'dual': 100, 'agree': 100}, 'job_failed': {'dual': 50, 'agree': 48}}


class CaseConstructionTests(unittest.TestCase):
    def test_case_input_uses_only_permitted_fields_and_cuts_at_classification_time(self):
        case = constructor.construct_case(input_event(), 'cascade-k8s')
        self.assertIsNotNone(case)
        allowed = set(constructor.SIGNAL_FIELDS) | {'content', 'classification_time'}
        self.assertTrue(set(case['input']) <= allowed)
        self.assertTrue(set(case['input']['content']) <= set(constructor.CONTENT_FIELDS))
        self.assertEqual('cascade-k8s', case['input']['collector_instance'])
        self.assertEqual('kubernetes', case['input']['domain'])
        late = input_event()
        late['signal']['content']['timestamp'] = '2026-09-08T01:50:00Z'
        self.assertIsNone(constructor.construct_case(late, 'cascade-k8s'))
        bad = input_event()
        bad['signal']['content']['timestamp'] = 'not-a-time'
        self.assertIsNone(constructor.construct_case(bad, 'cascade-k8s'))

    def test_payload_timestamp_absent_is_accepted_and_recorded_in_provenance(self):
        event = input_event()
        del event['signal']['content']['timestamp']
        case = constructor.construct_case(event, 'cascade-aap')
        self.assertIsNotNone(case)
        self.assertNotIn('timestamp', case['input']['content'])
        self.assertTrue(case['provenance'].get('payload_timestamp_absent'))

    def test_case_rejects_secrets_and_malformed_structure(self):
        leaked = input_event()
        leaked['signal']['content']['message'] = 'token sk-ABCDEF1234567890abcdef in payload'
        self.assertIsNone(constructor.construct_case(leaked, 'cascade-k8s'))
        embedded = input_event()
        embedded['signal']['content']['task'] = 'password=AbCdEfGh12345678'
        self.assertIsNone(constructor.construct_case(embedded, 'cascade-k8s'))
        operational = input_event()
        operational['signal']['content']['task'] = 'Print Admin credentials on '
        operational['signal']['content']['operation'] = 'update credential'
        accepted = constructor.construct_case(operational, 'cascade-aap')
        self.assertIsNotNone(accepted)
        self.assertIsNone(constructor.construct_case({'event_type': 'input'}, 'cascade-k8s'))
        bad_time = input_event(timestamp='2026-09-08 01:45:36')
        self.assertIsNone(constructor.construct_case(bad_time, 'cascade-k8s'))
        wrong_type = input_event(event_type='comparison')
        self.assertIsNone(constructor.construct_case(wrong_type, 'cascade-k8s'))
        no_labels = input_event()
        del no_labels['signal']['labels']
        self.assertIsNone(constructor.construct_case(no_labels, 'cascade-k8s'))

    def test_signal_identity_uniqueness_is_enforced(self):
        duplicate = input_event(timestamp='2026-09-08T01:46:00.000000+00:00')
        built = constructor.build_corpus([instance_rows(inputs=[input_event(), duplicate])])
        self.assertEqual(1, len(built['cases']))
        self.assertTrue(any('duplicate signal identity' in json.dumps(r) for r in built['rejections']))

    def test_rejections_carry_specific_reasons(self):
        leaked = input_event()
        leaked['signal']['content']['message'] = 'token sk-ABCDEF1234567890abcdef in payload'
        late = input_event(timestamp='2026-09-08T01:45:36.000000+00:00',
                           signal_id='33333333-3333-4333-8333-333333333333')
        late['signal']['signal_id'] = '33333333-3333-4333-8333-333333333333'
        late['signal']['content']['timestamp'] = '2026-09-08T01:50:00Z'
        built = constructor.build_corpus([instance_rows(inputs=[leaked, late])])
        reasons = {row['reason'] for row in built['rejections']}
        self.assertIn('potential secret material in payload', reasons)
        self.assertIn('payload timestamp violates the classification-time cut', reasons)

    def test_stratum_assignment_covers_all_four_strata(self):
        agreed = constructor.construct_reference(input_event(), comparison_event(), {})
        self.assertEqual('shadow-verified', agreed['stratum'])
        self.assertEqual('routine_noise', agreed['reference']['assessment'])
        disputed = constructor.construct_reference(input_event(), comparison_event(agreement=False), {})
        self.assertEqual('disagreement', disputed['stratum'])
        self.assertEqual('unknown', disputed['reference']['assessment'])
        self.assertIn('owner_adjudication', disputed['reference']['acceptable_next_actions'])
        semantic_only = comparison_event(generative=None, agreement=False, fallback_used=False,
                                         authoritative_backend='semantic')
        unverified = constructor.construct_reference(input_event(), semantic_only, {})
        self.assertEqual('unverified', unverified['stratum'])
        self.assertEqual('routine_noise', unverified['reference']['assessment'])
        suppressed = input_event(survived_nano=False)
        compressed = constructor.construct_reference(suppressed, None, {})
        self.assertEqual('unverified', compressed['stratum'])
        self.assertEqual('unknown', compressed['reference']['assessment'])
        self.assertEqual('dedupe', compressed['provenance']['compression_decision']['outcome'])
        quarantined = constructor.construct_reference(
            input_event(), comparison_event(), {'pod_failed': {'agent': 'dominant_noise_suppressor',
                                                               'quarantined_at': '2026-09-26T11:17:15Z',
                                                               'reason': 'synthetic'}})
        self.assertEqual('quarantined', quarantined['stratum'])
        self.assertIn('abstain', quarantined['reference']['acceptable_next_actions'])

    def test_post_classification_facts_never_enter_model_facing_input(self):
        corpus = constructor.build_corpus([instance_rows()])
        model_facing = json.dumps([case['input'] for case in corpus['cases']])
        for banned in ('final_label', 'agreement', 'nano_decisions', 'survived_nano', '_queue_bytes',
                       'fallback_used', 'authoritative_backend', 'input_hash', 'latency_ms'):
            self.assertNotIn(banned, model_facing)
        reference_side = json.dumps([case['reference'] for case in corpus['cases']] +
                                    [case['provenance'] for case in corpus['cases']])
        self.assertIn('routine_noise', reference_side)

    def test_model_exposure_provenance_lists_classifier_paths(self):
        dual = constructor.construct_reference(input_event(), comparison_event(), {})
        self.assertIn('semantic-classifier', dual['provenance']['classifier_paths'])
        self.assertIn('generative-micro:granite-2b-cpu', dual['provenance']['classifier_paths'])
        macro = comparison_event()
        macro['generative']['model_revision'] = 'granite-3-2-8b-instruct'
        escalated = constructor.construct_reference(input_event(), macro, {})
        self.assertIn('generative-macro:granite-3-2-8b-instruct', escalated['provenance']['classifier_paths'])
        suppressed = constructor.construct_reference(input_event(survived_nano=False), None, {})
        self.assertTrue(suppressed['provenance']['classifier_paths'])
        self.assertTrue(all(path.startswith('builtin-nano:') for path in
                            suppressed['provenance']['classifier_paths']))

    def test_orphaned_and_duplicate_comparisons_are_recorded_not_forced(self):
        orphan = comparison_event(signal_id='22222222-2222-4222-8222-222222222222')
        repeat = comparison_event(timestamp='2026-09-08T01:45:40.000000+00:00')
        built = constructor.build_corpus([instance_rows(comparisons=[comparison_event(), repeat, orphan])])
        self.assertEqual(1, len(built['cases']))
        self.assertEqual(1, built['stats']['orphaned_comparisons'])
        self.assertEqual(1, built['stats']['duplicate_comparisons'])

    def test_construction_is_deterministic_and_secret_free(self):
        rows = [instance_rows()]
        first = constructor.build_corpus(copy.deepcopy(rows))
        second = constructor.build_corpus(copy.deepcopy(rows))
        self.assertEqual(hashlib.sha256(json.dumps(first, sort_keys=True).encode()).hexdigest(),
                         hashlib.sha256(json.dumps(second, sort_keys=True).encode()).hexdigest())
        for case in first['cases']:
            constructor.scan_for_secrets(json.dumps(case, sort_keys=True))
        with self.assertRaises(ValueError):
            constructor.scan_for_secrets('bearer sha256~AbCdEf123456789012345678')


class DualEvidenceTests(unittest.TestCase):
    def test_type_volumes_follow_the_soak_agreement_semantics(self):
        first = comparison_event()
        mismatch = comparison_event(agreement=False, timestamp='2026-09-08T01:45:40.000000+00:00',
                                    signal_id='11111111-1111-4111-8111-111111111112')
        mismatch['signal']['signal_type'] = 'job_failed'
        semantic_only = comparison_event(generative=None, agreement=False, fallback_used=False,
                                         authoritative_backend='semantic',
                                         timestamp='2026-09-08T01:45:41.000000+00:00',
                                         signal_id='11111111-1111-4111-8111-111111111113')
        volumes = constructor.measure_type_volumes([first, mismatch, semantic_only])
        self.assertEqual({'pod_failed': {'dual': 1, 'agree': 1}, 'job_failed': {'dual': 1, 'agree': 0}},
                         volumes)


class CohortSplitTests(unittest.TestCase):
    def cases_for_split(self):
        cases = []
        for index in range(8):
            day = f'2026-09-0{index + 1}'
            domain = 'kubernetes' if index < 4 else 'aap'
            event = input_event(timestamp=day + 'T10:00:00.000000+00:00',
                                signal_id=f'0000000{index}-0000-4000-8000-00000000000{index}')
            event['signal']['signal_id'] = event['signal_id']
            event['signal']['content']['timestamp'] = day + 'T09:00:00Z'
            event['signal']['labels']['domain'] = domain
            case = constructor.construct_case(event, 'cascade-k8s')
            case['stratum'] = 'unverified'
            cases.append(case)
        return cases

    def test_cohorts_are_source_and_time_disjoint(self):
        split = constructor.split_cohorts(self.cases_for_split(), '2026-09-05T00:00:00+00:00')
        dev_domains = {c['lineage']['domain'] for c in split['development']}
        fresh_domains = {c['lineage']['domain'] for c in split['fresh']}
        self.assertFalse(dev_domains & fresh_domains)
        dev_times = [c['lineage']['classification_time'] for c in split['development']]
        fresh_times = [c['lineage']['classification_time'] for c in split['fresh']]
        self.assertTrue(max(dev_times) < min(fresh_times))

    def test_shared_domains_across_the_boundary_are_refused(self):
        cases = self.cases_for_split()
        cases[4]['lineage']['domain'] = 'kubernetes'
        with self.assertRaises(ValueError):
            constructor.split_cohorts(cases, '2026-09-05T00:00:00+00:00')

    def test_degenerate_split_is_refused(self):
        with self.assertRaises(ValueError):
            constructor.split_cohorts(self.cases_for_split(), '2026-10-01T00:00:00+00:00')
        with self.assertRaises(ValueError):
            constructor.split_cohorts([], '2026-09-05T00:00:00+00:00')


class CapabilityRecordTests(unittest.TestCase):
    def record_kwargs(self, **overrides):
        kwargs = {'record_id': 'rec-1', 'profile_id': 'semantic-classifier-service',
                  'profile_config': {'path': 'semantic', 'model_revision': 'c5f5' * 10},
                  'task_kind': 'signal-classification', 'rubric_revision': 'anchors-v8',
                  'environment': 'cascade-compression/synthetic', 'sensitivities': ['private'],
                  'input_unit': 'items', 'observed_at': '2026-09-08T00:30:13+00:00',
                  'expires_at': '2026-10-16T16:00:00+00:00', 'quality_evidence': {'type_volumes': full_volumes()},
                  'load_points': [{'concurrency': 1, 'input_size_max': 1, 'response_p95_ms': 42}],
                  'preference_rank': 1}
        kwargs.update(overrides)
        return kwargs

    def test_record_conforms_to_consumer_contract_semantics(self):
        record = constructor.build_capability_record(**self.record_kwargs())
        self.assertEqual([], constructor.verify_contract(record))
        self.assertEqual('passed', record['quality'])
        self.assertIs(False, record['authorizes_execution'])
        self.assertEqual(set(constructor.RECORD_FIELDS), set(record))
        self.assertTrue(constructor.SHA256_RE.match(record['profile_sha256']))

    def test_quality_unknown_is_never_promoted_from_insufficient_volume(self):
        record = constructor.build_capability_record(**self.record_kwargs(
            quality_evidence={'type_volumes': thin_volumes()}))
        self.assertEqual('unknown', record['quality'])
        mixed = dict(full_volumes())
        mixed['pod_failed'] = {'dual': 100, 'agree': 100}
        mixed['job_failed'] = {'dual': 40, 'agree': 20}
        failing = constructor.build_capability_record(**self.record_kwargs(
            quality_evidence={'type_volumes': mixed}))
        self.assertEqual('failed', failing['quality'])
        empty = constructor.build_capability_record(**self.record_kwargs(quality_evidence={'type_volumes': {}}))
        self.assertEqual('unknown', empty['quality'])
        self.assertIn('quality', json.dumps(empty))

    def test_malformed_records_are_refused(self):
        base = constructor.build_capability_record(**self.record_kwargs())
        extra = dict(base, unexpected_field=1)
        self.assertTrue(constructor.verify_contract(extra))
        authorized = dict(base, authorizes_execution=True)
        self.assertTrue(constructor.verify_contract(authorized))
        bad_digest = dict(base, profile_sha256='zz')
        self.assertTrue(constructor.verify_contract(bad_digest))
        empty_interval = dict(base, expires_at='2026-09-01T00:00:00+00:00')
        self.assertTrue(constructor.verify_contract(empty_interval))
        naive = dict(base, observed_at='2026-09-08T00:30:13')
        self.assertTrue(constructor.verify_contract(naive))
        dup_load = dict(base, load_points=[{'concurrency': 1, 'input_size_max': 1, 'response_p95_ms': 42},
                                           {'concurrency': 1, 'input_size_max': 2, 'response_p95_ms': 50}])
        self.assertTrue(constructor.verify_contract(dup_load))
        dup_sens = dict(base, sensitivities=['private', 'private'])
        self.assertTrue(constructor.verify_contract(dup_sens))
        bad_unit = dict(base, input_unit='signals')
        self.assertTrue(constructor.verify_contract(bad_unit))
        bad_quality = dict(base, quality='excellent')
        self.assertTrue(constructor.verify_contract(bad_quality))
        bad_rank = dict(base, preference_rank=-1)
        self.assertTrue(constructor.verify_contract(bad_rank))
        empty_points = dict(base, load_points=[{'concurrency': 0, 'input_size_max': 1, 'response_p95_ms': 42}])
        self.assertTrue(constructor.verify_contract(empty_points))

    def test_record_set_uniqueness_is_enforced(self):
        first = constructor.build_capability_record(**self.record_kwargs())
        second = constructor.build_capability_record(**self.record_kwargs(record_id='rec-2'))
        problems = constructor.verify_record_set([first, second])
        self.assertTrue(any('profile_id' in problem for problem in problems))
        third = constructor.build_capability_record(**self.record_kwargs(
            record_id='rec-2', profile_id='semantic-classifier-service:job_failed',
            task_kind='signal-classification/job_failed'))
        self.assertEqual([], constructor.verify_record_set([first, third]))

    def test_builder_refuses_malformed_load_points_and_times(self):
        with self.assertRaises(ValueError):
            constructor.build_capability_record(**self.record_kwargs(
                load_points=[{'concurrency': 1, 'input_size_max': 1, 'response_p95_ms': 0}]))
        with self.assertRaises(ValueError):
            constructor.build_capability_record(**self.record_kwargs(expires_at='2026-09-01T00:00:00+00:00'))
        with self.assertRaises(ValueError):
            constructor.build_capability_record(**self.record_kwargs(sensitivities=[]))


class AnchorFreezeTests(unittest.TestCase):
    def freeze_inputs(self):
        proposal = {'taxonomy_revision': 'cascade-classification-anchors-v9-proposed',
                    'activation_status': 'pending_validation',
                    'anchors': {'routine_noise': ['synthetic anchor one', 'synthetic anchor two']}}
        report = {'pipeline': 'anchor-bootstrap', 'status': 'pending_validation',
                  'gaps': [{'signal_type': 'pod_failed', 'count': 3, 'agreement_rate': 1.0}]}
        return (proposal, report)

    def test_anchor_freeze_binds_content_deterministically(self):
        proposal, report = self.freeze_inputs()
        freeze = constructor.build_anchor_freeze(
            [{'instance': 'cascade-aap', 'file': 'proposed-1.json', 'content': proposal}],
            [{'instance': 'cascade-aap', 'file': 'report-1.json', 'content': report}],
            {'cascade-aap': ['mono_severity:ceph_health_ok:info']},
            {'captured_at': '2026-10-16T16:30:00+00:00', 'source_digests': {}})
        again = constructor.build_anchor_freeze(
            [{'instance': 'cascade-aap', 'file': 'proposed-1.json', 'content': copy.deepcopy(proposal)}],
            [{'instance': 'cascade-aap', 'file': 'report-1.json', 'content': copy.deepcopy(report)}],
            {'cascade-aap': ['mono_severity:ceph_health_ok:info']},
            {'captured_at': '2026-10-16T16:30:00+00:00', 'source_digests': {}})
        self.assertEqual(freeze['freeze_sha256'], again['freeze_sha256'])
        mutated = copy.deepcopy(proposal)
        mutated['anchors']['routine_noise'].append('mutated anchor')
        changed = constructor.build_anchor_freeze(
            [{'instance': 'cascade-aap', 'file': 'proposed-1.json', 'content': mutated}],
            [{'instance': 'cascade-aap', 'file': 'report-1.json', 'content': report}],
            {'cascade-aap': ['mono_severity:ceph_health_ok:info']},
            {'captured_at': '2026-10-16T16:30:00+00:00', 'source_digests': {}})
        self.assertNotEqual(freeze['freeze_sha256'], changed['freeze_sha256'])

    def test_anchor_freeze_claims_no_promotion(self):
        proposal, report = self.freeze_inputs()
        freeze = constructor.build_anchor_freeze(
            [{'instance': 'cascade-aap', 'file': 'proposed-1.json', 'content': proposal}],
            [{'instance': 'cascade-aap', 'file': 'report-1.json', 'content': report}],
            {'cascade-aap': []}, {'captured_at': '2026-10-16T16:30:00+00:00', 'source_digests': {}})
        self.assertFalse(freeze['binding']['any_anchor_promoted'])
        self.assertIn('transfer_comparison_declared_not_run', freeze['binding'])
        for proposal_record in freeze['proposals']:
            self.assertEqual('pending_validation', proposal_record['content']['activation_status'])
        self.assertIn('anchor_sha256', freeze['proposals'][0])


if __name__ == '__main__':
    unittest.main()
