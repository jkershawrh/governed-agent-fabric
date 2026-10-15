import copy
import unittest

import public_benchmark as benchmark
import reference_audit
import reference_review


def fixtures():
    cases = []
    for name, text, label in [('positive', 'Évidence: California law governs this agreement.', True),
                              ('negative', 'Fees are payable monthly.', False),
                              ('ambiguous', 'Give notice [redacted] before renewal.', True)]:
        reference = {'relevant': label}
        cases.append({'id': name, 'origin': 'actual-exposed',
            'input': {'category': 'Governing Law' if name != 'ambiguous' else 'Notice Period To Terminate Renewal',
                      'excerpt': text},
            'reference': reference, 'reference_sha256': benchmark.digest(reference)})
    packet = reference_audit.review_packet(cases)
    decisions = []
    for case in cases:
        positive = case['id'] == 'positive'
        unresolved = case['id'] == 'ambiguous'
        quote = 'California law governs this agreement.' if positive else None
        start = case['input']['excerpt'].find(quote) if quote else None
        decisions.append({'case_id': case['id'], 'input_sha256': benchmark.digest(case['input']),
            'relevant': None if unresolved else positive,
            'status': 'unresolved' if unresolved else 'resolved',
            'supporting_quote': quote, 'start': start, 'end': start + len(quote) if quote else None,
            'rationale': 'The applicable law is specified.' if positive else
                'The notice duration is redacted.' if unresolved else 'Only payment timing is stated; no applicable law clause.',
            'ambiguity_note': 'The duration is unavailable.' if unresolved else None})
    review = {'schema_version': reference_review.REVIEW_VERSION, 'raw_submission_sha256': 'a'*64,
        'completed_at': '2026-10-15T01:00:00+00:00',
        'reviewer': {'id': 'separate-agent', 'method': 'model-based', 'context': 'independent-context',
                     'prior_labels_accessed': False, 'candidate_results_accessed': False},
        'packet_sha256': [packet['packet_sha256']], 'cases': decisions}
    return cases, [packet], review


class ReferenceReviewTests(unittest.TestCase):
    def test_complete_review_preserves_every_case_and_never_promotes(self):
        cases, packets, review = fixtures()
        before = copy.deepcopy((cases, packets, review))
        report = reference_review.assess(cases, packets, review)
        self.assertEqual(before, (cases, packets, review))
        self.assertEqual(3, report['planned_cases'])
        self.assertEqual({'agreement': 2, 'disputed': 0, 'unresolved': 1}, report['counts'])
        self.assertEqual('GREEN', report['intake_integrity'])
        self.assertEqual('AMBER', report['reference_integrity'])
        self.assertFalse(report['reference_adopted'])
        self.assertFalse(report['authorizes_execution'])
        self.assertEqual(review['cases'][0], report['cases'][0]['review'])
        self.assertEqual(cases[2]['reference'], report['cases'][2]['provisional_reference'])

    def test_exact_quote_and_unicode_character_offsets_are_required(self):
        cases, packets, review = fixtures()
        reference_review.assess(cases, packets, review)
        for change in ({'supporting_quote': 'invented'}, {'start': True}, {'end': 9999},
                       {'start': 11}, {'supporting_quote': None, 'start': None, 'end': None}):
            bad = copy.deepcopy(review); bad['cases'][0].update(change)
            with self.assertRaises(ValueError): reference_review.assess(cases, packets, bad)

    def test_missing_duplicate_and_extra_cases_fail_the_whole_intake(self):
        cases, packets, review = fixtures()
        for rows in (review['cases'][:-1], review['cases']+[review['cases'][0]],
                     review['cases']+[{**review['cases'][0], 'case_id': 'extra'}]):
            with self.assertRaises(ValueError):
                reference_review.assess(cases, packets, {**review, 'cases': rows})
        with self.assertRaises(ValueError): reference_review.assess(cases+cases, packets, review)

    def test_packet_input_definition_and_original_label_integrity(self):
        cases, packets, review = fixtures()
        for field, value in [('input_sha256', 'b'*64), ('definition', 'a different task'),
                             ('excerpt', 'changed'), ('unexpected_label', True)]:
            bad = copy.deepcopy(packets); bad[0]['cases'][0][field] = value
            bad[0]['packet_sha256'] = benchmark.digest(bad[0]['cases'])
            changed_review = {**review, 'packet_sha256': [bad[0]['packet_sha256']]}
            with self.assertRaises(ValueError): reference_review.assess(cases, bad, changed_review)
        changed_cases = copy.deepcopy(cases); changed_cases[0]['reference']['relevant'] = False
        with self.assertRaises(ValueError): reference_review.assess(changed_cases, packets, review)
        bad = copy.deepcopy(review); bad['cases'][0]['input_sha256'] = 'b'*64
        with self.assertRaises(ValueError): reference_review.assess(cases, packets, bad)
        with self.assertRaises(ValueError): reference_review.assess(cases, packets, {**review, 'packet_sha256': ['b'*64]})

    def test_invalid_types_status_and_absence_rationale_are_rejected(self):
        cases, packets, review = fixtures()
        for change in ({'relevant': 1}, {'relevant': 'false'}, {'relevant': None},
                       {'status': 'unresolved'}, {'status': 'approved'}, {'rationale': '   '},
                       {'reference_adopted': True}, {'start': 0, 'end': 1}):
            bad = copy.deepcopy(review); bad['cases'][1].update(change)
            with self.assertRaises(ValueError): reference_review.assess(cases, packets, bad)

    def test_disagreement_is_preserved_as_dispute_without_regrading(self):
        cases, packets, review = fixtures()
        review['cases'][0].update(relevant=False, supporting_quote=None, start=None, end=None,
                                  rationale='Reviewer disagrees with the provisional label.')
        report = reference_review.assess(cases, packets, review)
        self.assertEqual({'agreement': 1, 'disputed': 1, 'unresolved': 1}, report['counts'])
        self.assertTrue(report['cases'][0]['provisional_reference']['relevant'])
        self.assertFalse(report['cases'][0]['review']['relevant'])
        self.assertEqual('AMBER', report['reference_integrity'])

    def test_reviewer_provenance_is_required_and_is_not_truth_attestation(self):
        cases, packets, review = fixtures()
        for field, value in [('prior_labels_accessed', True), ('candidate_results_accessed', 0),
                             ('method', 'unknown'), ('context', 'shared'), ('id', '')]:
            bad = copy.deepcopy(review); bad['reviewer'][field] = value
            with self.assertRaises(ValueError): reference_review.assess(cases, packets, bad)
        for field, value in [('raw_submission_sha256', 'wrong'), ('completed_at', 'yesterday'),
                             ('completed_at', '2026-10-15T01:00:00')]:
            with self.assertRaises(ValueError): reference_review.assess(cases, packets, {**review, field: value})
        review['cases'][2].update(relevant=True, status='resolved', supporting_quote='notice [redacted] before renewal',
                                  start=5, end=37)
        # A unanimous, syntactically bound model review still is not automatic reference adoption.
        report = reference_review.assess(cases, packets, review)
        self.assertEqual(3, report['counts']['agreement'])
        self.assertEqual('AMBER', report['reference_integrity'])
        self.assertFalse(report['reference_adopted'])


if __name__ == '__main__': unittest.main()
