import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import public_benchmark as benchmark
import reference_audit
from scripts import prepare_public_review_v2 as preparation


def h(text):
    return hashlib.sha256(text.encode()).hexdigest()


def document(number):
    title = 'synthetic-contract-%02d' % number
    law = 'This agreement is governed by the laws of New York.'
    renewal = 'Either party may prevent renewal with thirty days prior written notice.'
    text = (title + '. ' + law + ' ' + renewal).ljust(1800, ' ') + title + ': administrative provisions.'
    return {'title': title, 'paragraphs': [{'context': text, 'qas': [
        {'id': title + '__Governing Law', 'answers': [{'answer_start': text.index(law), 'text': law}]},
        {'id': title + '__Notice Period To Terminate Renewal',
         'answers': [{'answer_start': text.index(renewal), 'text': renewal}]}]}]}


def archive(documents):
    target = io.BytesIO()
    with zipfile.ZipFile(target, 'w') as stream:
        stream.writestr('CUADv1.json', json.dumps({'data': documents}))
        stream.writestr('test.json', json.dumps({'data': documents[:1]}))
    return target.getvalue()


class PublicReviewCohortsV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'synthetic.zip'
        self.documents = [document(i) for i in range(14)]
        self.blob = archive(self.documents)
        self.path.write_bytes(self.blob)
        case = {'id': 'retained-history', 'input': {'category': 'Governing Law',
                'excerpt': self.documents[1]['paragraphs'][0]['context'][:1800]},
                'reference_provenance': {'source_document': self.documents[1]['title']}}
        self.history = {'cases': [case], 'cases_sha256': benchmark.digest([case])}

    def prepare(self, **kwargs):
        options = {'exposed_excerpt_hashes': [h('authored exposed input')]}
        options.update(kwargs)
        with patch.object(benchmark, 'ARCHIVE_SHA256', hashlib.sha256(self.blob).hexdigest()):
            return preparation.prepare(self.path, [self.history], per_label=1, **options)

    def cases(self, report):
        return [case for cohort in report['cohorts'].values() for case in cohort['cases']]

    def test_all_eight_sources_unique_and_all_original_source_checks_pass(self):
        report = self.prepare()
        cases = self.cases(report)
        self.assertEqual(8, report['planned_cases'])
        self.assertEqual(8, len({c['reference_provenance']['source_document'] for c in cases}))
        self.assertEqual(8, len({h(c['input']['excerpt']) for c in cases}))
        self.assertEqual('fabric.public-review-cohorts/v2', report['schema_version'])
        for cohort in report['cohorts'].values():
            self.assertEqual(4, cohort['case_count'])
            self.assertEqual(4, cohort['source_document_count'])
            self.assertEqual('GREEN', cohort['source_alignment'])
            self.assertEqual('AMBER', cohort['reference_integrity'])
            self.assertEqual(benchmark.digest(cohort['cases']), cohort['cases_sha256'])
        self.assertEqual(0, report['model_calls'])
        self.assertIs(False, report['authorizes_execution'])

    def test_complete_test_history_and_exposed_excerpt_exclusions(self):
        baseline = self.prepare()
        excerpt = self.cases(baseline)[0]['input']['excerpt']
        report = self.prepare(exposed_excerpt_hashes=[h(excerpt)])
        self.assertNotIn(h(excerpt), {h(c['input']['excerpt']) for c in self.cases(report)})
        forbidden = {d['title'] for d in self.documents[:2]}
        self.assertFalse(forbidden & {c['reference_provenance']['source_document'] for c in self.cases(report)})
        self.assertEqual(2, report['excluded_excerpt_count'])
        self.assertEqual([self.history['cases_sha256']], report['history_cases_sha256'])

    def test_packet_has_all_inputs_but_no_cohort_labels_or_annotations(self):
        report = self.prepare()
        packet = report['review_packet']
        expected = {c['id']: benchmark.digest(c['input']) for c in self.cases(report)}
        self.assertEqual(expected, {c['case_id']: c['input_sha256'] for c in packet['cases']})
        for item in packet['cases']:
            self.assertEqual({'case_id', 'category', 'definition', 'excerpt', 'input_sha256'}, set(item))
        self.assertEqual(benchmark.digest(packet['cases']), packet['packet_sha256'])

    def test_repeatability_and_input_history_unchanged(self):
        before = copy.deepcopy(self.history)
        self.assertEqual(self.prepare(), self.prepare())
        self.assertEqual(before, self.history)

    def test_full_length_valid_seed_produces_valid_blind_packet(self):
        report = self.prepare(seed='x' * 128)
        self.assertEqual(8, len(report['review_packet']['cases']))
        self.assertLessEqual(len(report['review_packet']['ordering_seed']), 128)

    def test_bad_archive_history_and_exposure_metadata_refused(self):
        for values in ([], ['bad'], 'a' * 64):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.prepare(exposed_excerpt_hashes=values)
        self.path.write_bytes(b'not the pinned archive')
        with self.assertRaisesRegex(ValueError, 'archive'):
            self.prepare()
        self.path.write_bytes(self.blob)
        self.history['cases'][0]['input']['excerpt'] = 'tampered'
        with self.assertRaisesRegex(ValueError, 'history'):
            self.prepare()

    def test_missing_history_excerpt_refused_even_if_bundle_digest_matches(self):
        del self.history['cases'][0]['input']
        self.history['cases_sha256'] = benchmark.digest(self.history['cases'])
        with self.assertRaisesRegex(ValueError, 'history'):
            self.prepare()

    def test_source_audit_failure_prevents_review_packet(self):
        with patch.object(reference_audit, 'check_case', return_value={'source_alignment': 'RED'}), \
                patch.object(reference_audit, 'review_packet') as packet:
            with self.assertRaisesRegex(ValueError, 'alignment'):
                self.prepare()
            packet.assert_not_called()

    def test_duplicate_excerpt_capacity_cannot_be_hidden_by_many_documents(self):
        duplicate = document(0)['paragraphs'][0]
        for doc in self.documents:
            para = doc['paragraphs'][0]
            para['context'] = duplicate['context']
            for index, question in enumerate(para['qas']):
                question['answers'] = copy.deepcopy(duplicate['qas'][index]['answers'])
        self.blob = archive(self.documents)
        self.path.write_bytes(self.blob)
        with self.assertRaisesRegex(ValueError, 'capacity'):
            self.prepare()


if __name__ == '__main__':
    unittest.main()
