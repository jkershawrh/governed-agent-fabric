import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import public_benchmark
import reference_audit
from workload_pipeline import freeze, run
from test_local_benchmark import manifest


class SourceAuditTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)/'source.zip'
        self.text = 'Formed in California. ' + 'x'*1780 + ' This agreement is governed by California law.'
        self.answers = [
            {'text': 'California', 'answer_start': self.text.index('California')},
            {'text': 'This agreement is governed by California law.', 'answer_start': self.text.index('This agreement')}]
        self.question = 'source__Governing Law'
        self.write_archive()
        self.hash_patch = patch.object(public_benchmark, 'ARCHIVE_SHA256', hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.hash_patch.start()
        self.addCleanup(self.hash_patch.stop)

    def write_archive(self):
        with zipfile.ZipFile(self.path, 'w') as z:
            z.writestr('test.json', json.dumps({'data': [{'title': 'source', 'paragraphs': [
                {'context': self.text, 'qas': [{'id': self.question, 'answers': self.answers}]}]}]}))

    def case(self, start=0, end=100, name='case-1'):
        full = [a for a in self.answers if start <= a['answer_start'] and a['answer_start']+len(a['text']) <= end]
        ref = {'relevant': bool(full)}
        return {'id': name, 'origin': 'actual-exposed', 'input': {'category': 'Governing Law', 'excerpt': self.text[start:end]},
            'reference': ref, 'reference_sha256': public_benchmark.digest(ref),
            'reference_provenance': {'dataset': 'CUAD-v1', 'archive_sha256': public_benchmark.ARCHIVE_SHA256,
                'source_document': 'source', 'source_start': start, 'source_end': end,
                'question_id': self.question, 'original_answers': full}}

    def audit(self, case):
        return reference_audit.audit([case], self.path)['cases'][0]

    def test_source_alignment_does_not_claim_semantic_validity(self):
        row = self.audit(self.case())
        self.assertEqual('GREEN', row['source_alignment'])
        self.assertEqual('AMBER', row['reference_integrity'])
        self.assertIn('short-answer-only-positive', row['review_flags'])
        self.assertFalse(row['authorizes_execution'])

    def test_full_clause_and_negative_still_require_review(self):
        for case in [self.case(1802, len(self.text)), self.case(100, 200)]:
            row = self.audit(case)
            self.assertEqual('GREEN', row['source_alignment'])
            self.assertEqual('AMBER', row['reference_integrity'])
            self.assertEqual([], row['review_flags'])

    def test_modified_excerpt_is_rejected_even_with_recomputed_hashes(self):
        case = self.case();case['input']['excerpt'] = 'A different excerpt.'
        self.assertEqual('RED', self.audit(case)['source_alignment'])

    def test_wrong_label_and_forged_recorded_annotations_are_rejected(self):
        case = self.case();case['reference'] = {'relevant': False};case['reference_sha256'] = public_benchmark.digest(case['reference'])
        self.assertEqual('RED', self.audit(case)['source_alignment'])
        case = self.case();case['reference_provenance']['original_answers'] = []
        self.assertEqual('RED', self.audit(case)['source_alignment'])

    def test_missing_source_and_wrong_question_or_category_are_rejected(self):
        for key, value in [('source_document', 'absent'), ('question_id', 'wrong'), ('source_start', True), ('source_end', 999999)]:
            case = self.case();case['reference_provenance'][key] = value
            self.assertEqual('RED', self.audit(case)['source_alignment'])
        case = self.case();case['input']['category'] = 'Notice Period To Terminate Renewal'
        self.assertEqual('RED', self.audit(case)['source_alignment'])

    def test_partial_annotation_overlap_is_not_a_negative(self):
        case = self.case(15, 100)
        self.assertFalse(case['reference']['relevant'])
        self.assertEqual('RED', self.audit(case)['source_alignment'])

    def test_archive_identity_is_checked_before_labels(self):
        with self.path.open('ab') as stream:stream.write(b'tampered')
        with self.assertRaisesRegex(ValueError, 'archive'):
            reference_audit.audit([self.case()], self.path)

    def test_duplicate_case_ids_refuse_an_incomplete_audit(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            reference_audit.audit([self.case(), self.case()], self.path)

    def test_bad_case_does_not_drop_other_denominators(self):
        bad = self.case(name='bad');bad['input']['excerpt'] = 'wrong'
        result = reference_audit.audit([bad, self.case(name='good')], self.path)
        self.assertEqual(2, result['planned_cases'])
        self.assertEqual(2, len(result['cases']))
        self.assertEqual(['RED', 'GREEN'], [c['source_alignment'] for c in result['cases']])

    def test_packet_is_label_blind_deterministic_and_input_bound(self):
        cases = [self.case(name='a'), self.case(100, 200, name='b')]
        for case in cases:case['recordings'] = {'hidden-model': {'output': 'SECRET-ANSWER'}}
        packet = reference_audit.review_packet(cases, seed='test-review-v1')
        self.assertEqual(packet, reference_audit.review_packet(cases, seed='test-review-v1'))
        self.assertNotIn('SECRET-ANSWER', json.dumps(packet))
        self.assertNotIn('reference', json.dumps(packet['cases']))
        self.assertEqual(2, len(packet['cases']))
        for row in packet['cases']:
            self.assertEqual({'case_id','category','definition','excerpt','input_sha256'}, set(row))
            source = next(c for c in cases if c['id'] == row['case_id'])
            self.assertEqual(public_benchmark.digest(source['input']), row['input_sha256'])


class ReferenceScreenTests(unittest.TestCase):
    def test_matching_unreviewed_labels_cannot_pass_development_screen(self):
        report = run(freeze(manifest()))
        cell = report['cells'][0]
        self.assertEqual('GREEN', cell['gates']['quality'])
        self.assertEqual('AMBER', cell['gates']['reference_integrity'])
        self.assertTrue(cell['reference_agreement_screen_passed'])
        self.assertFalse(cell['development_screen_passed'])
        self.assertFalse(cell['eligible'])


if __name__ == '__main__':unittest.main()
