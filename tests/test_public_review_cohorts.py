import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import public_benchmark
from scripts import prepare_public_review_v1 as preparation


def source_document(number):
    title = 'contract-' + str(number)
    governing = 'This agreement is governed by the laws of New York.'
    renewal = 'Either party may prevent renewal by giving thirty days prior written notice.'
    text = (governing + ' ' + renewal).ljust(1800, ' ') + 'Unrelated administrative provisions.'
    return {'title': title, 'paragraphs': [{'context': text, 'qas': [
        {'id': title + '__Governing Law', 'answers': [{'answer_start': 0, 'text': governing}]},
        {'id': title + '__Notice Period To Terminate Renewal',
         'answers': [{'answer_start': text.index(renewal), 'text': renewal}]}]}]}


def archive_bytes(documents=None, test_titles=('contract-0',)):
    documents = documents if documents is not None else [source_document(i) for i in range(20)]
    target = io.BytesIO()
    with zipfile.ZipFile(target, 'w') as z:
        z.writestr('CUADv1.json', json.dumps({'data': documents}))
        z.writestr('test.json', json.dumps({'data': [d for d in documents if d['title'] in test_titles]}))
    return target.getvalue()


class PublicReviewCohortTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.archive = Path(self.temp.name) / 'source.zip'
        self.blob = archive_bytes()
        self.archive.write_bytes(self.blob)
        self.pinned = hashlib.sha256(self.blob).hexdigest()
        self.history = {'cases': [{'id': 'old', 'reference_provenance': {'source_document': 'contract-1'}}]}
        self.history['cases_sha256'] = public_benchmark.digest(self.history['cases'])

    def prepare(self, **kwargs):
        with patch.object(public_benchmark, 'ARCHIVE_SHA256', self.pinned):
            return preparation.prepare(self.archive, [self.history], per_label=1, **kwargs)

    def test_sources_are_excluded_across_categories_and_cohorts_keep_denominators(self):
        report = self.prepare()
        self.assertEqual(8, report['planned_cases'])
        groups = report['cohorts']
        self.assertEqual(['qualification', 'confirmation'], list(groups))
        source_sets = []
        for cohort in groups.values():
            self.assertEqual(4, cohort['case_count'])
            self.assertEqual('GREEN', cohort['source_alignment'])
            self.assertEqual('AMBER', cohort['reference_integrity'])
            pairs = [(c['reference_provenance']['source_document'], c['input']['category']) for c in cohort['cases']]
            self.assertEqual(len(pairs), len(set(pairs)))
            titles = {pair[0] for pair in pairs}
            self.assertFalse(titles & {'contract-0', 'contract-1'})
            source_sets.append(titles)
            self.assertEqual(cohort['cases_sha256'], public_benchmark.digest(cohort['cases']))
        self.assertFalse(source_sets[0] & source_sets[1])
        self.assertEqual(0, report['model_calls'])
        self.assertFalse(report['authorizes_execution'])

    def test_same_inputs_produce_same_complete_result(self):
        self.assertEqual(self.prepare(), self.prepare())

    def test_blind_packet_has_all_inputs_and_no_labels_cohort_or_annotations(self):
        report = self.prepare()
        packet = report['review_packet']
        self.assertEqual(8, len(packet['cases']))
        for row in packet['cases']:
            self.assertEqual({'case_id', 'category', 'definition', 'excerpt', 'input_sha256'}, set(row))
        inputs = {c['id']: public_benchmark.digest(c['input'])
                  for group in report['cohorts'].values() for c in group['cases']}
        self.assertEqual(inputs, {c['case_id']: c['input_sha256'] for c in packet['cases']})

    def test_untrusted_archive_and_tampered_history_are_refused(self):
        self.archive.write_bytes(b'not the pinned archive')
        with self.assertRaisesRegex(ValueError, 'archive'):
            self.prepare()
        self.archive.write_bytes(self.blob)
        self.history['cases'][0]['reference_provenance']['source_document'] = 'forged'
        with self.assertRaisesRegex(ValueError, 'history'):
            self.prepare()

    def test_archive_path_replacement_cannot_change_verified_source_bytes(self):
        read_bytes = Path.read_bytes
        replaced = []
        def read_then_replace(path):
            data = read_bytes(path)
            if path == self.archive and not replaced:
                path.write_bytes(archive_bytes([source_document(999)]))
                replaced.append(True)
            return data
        expected = self.prepare()
        with patch.object(Path, 'read_bytes', read_then_replace):
            actual = self.prepare()
        self.assertTrue(replaced)
        self.assertEqual(expected, actual)

    def test_insufficient_strata_and_invalid_parameters_are_refused(self):
        with patch.object(public_benchmark, 'ARCHIVE_SHA256', self.pinned):
            with self.assertRaisesRegex(ValueError, 'Insufficient'):
                preparation.prepare(self.archive, [self.history], per_label=20)
            for value in (True, 0, -1, 1.5):
                with self.assertRaises(ValueError):
                    preparation.prepare(self.archive, [self.history], per_label=value)
            for value in ('', 'x' * 129):
                with self.assertRaises(ValueError):
                    preparation.prepare(self.archive, [self.history], per_label=1, seed=value)

    def test_duplicate_sources_and_malformed_annotations_are_refused(self):
        for kind in ('duplicate', 'annotation'):
            docs = [source_document(i) for i in range(20)]
            if kind == 'duplicate':
                docs.append(copy.deepcopy(docs[1]))
            else:
                docs[1]['paragraphs'][0]['qas'][0]['answers'][0]['answer_start'] = -1
            blob = archive_bytes(docs)
            self.archive.write_bytes(blob)
            self.pinned = hashlib.sha256(blob).hexdigest()
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.prepare()

    def test_partial_annotation_window_is_excluded_and_stays_in_accounting(self):
        docs = [source_document(i) for i in range(20)]
        target = docs[2]['paragraphs'][0]
        target['context'] = 'x' * 1795 + 'governing clause across boundary' + ' ' * 1800
        target['qas'][0]['answers'] = [{'answer_start': 1795, 'text': 'governing clause across boundary'}]
        target['qas'][1]['answers'] = []
        blob = archive_bytes(docs)
        self.archive.write_bytes(blob)
        self.pinned = hashlib.sha256(blob).hexdigest()
        result = self.prepare()
        self.assertEqual(2, result['partial_windows_excluded'])
        for group in result['cohorts'].values():
            self.assertTrue(all(c['reference_provenance']['source_member'] == 'CUADv1.json' for c in group['cases']))


if __name__ == '__main__':
    unittest.main()
