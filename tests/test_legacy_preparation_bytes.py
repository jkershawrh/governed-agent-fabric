"""The legacy selector must parse exactly the archive bytes it verified."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import public_benchmark


def fixture_archive(prefix):
    documents = []
    for index in range(5):
        title = prefix + str(index)
        annotation = 'Synthetic source annotation.'
        documents.append({'title': title, 'paragraphs': [{
            'context': annotation + 'x' * 3600,
            'qas': [{'id': title + '__' + category,
                     'answers': [{'answer_start': 0, 'text': annotation}]}
                    for category in public_benchmark.DEFINITIONS]}]})
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        archive.writestr('test.json', json.dumps({'data': documents}))
    return output.getvalue()


class LegacyPreparationByteIntegrity(unittest.TestCase):
    def test_path_replacement_does_not_change_verified_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'source.zip'
            trusted, replacement = fixture_archive('trusted-'), fixture_archive('replacement-')
            path.write_bytes(trusted)
            expected_archive_hash = hashlib.sha256(trusted).hexdigest()
            original_read = Path.read_bytes
            replaced = []

            def replace_after_read(current):
                verified = original_read(current)
                if current == path and not replaced:
                    path.write_bytes(replacement)
                    replaced.append(True)
                return verified

            with patch.object(public_benchmark, 'ARCHIVE_SHA256', expected_archive_hash):
                expected = public_benchmark.prepare(path, per_label=1)
                with patch.object(Path, 'read_bytes', replace_after_read):
                    actual = public_benchmark.prepare(path, per_label=1)
            self.assertTrue(replaced)
            self.assertEqual(expected_archive_hash, actual['archive_sha256'])
            self.assertEqual(expected['cases_sha256'], actual['cases_sha256'])
            self.assertEqual(expected['source_test_json_sha256'], actual['source_test_json_sha256'])
