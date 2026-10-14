import json
from pathlib import Path
import unittest
from unittest.mock import patch
import zipfile

import reference_audit
import test_reference_audit as fixtures


class VerifiedArchiveBytesTests(unittest.TestCase):
    def test_file_replacement_cannot_change_the_already_verified_archive(self):
        fixture = fixtures.SourceAuditTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        case = fixture.case()
        original_read = Path.read_bytes

        def replace_after_read(path):
            data = original_read(path)
            if path == fixture.path:
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr('test.json', json.dumps({'data': []}))
            return data

        with patch.object(Path, 'read_bytes', replace_after_read):
            result = reference_audit.audit([case], fixture.path)
        self.assertEqual('GREEN', result['source_alignment'])
        self.assertEqual('AMBER', result['reference_integrity'])


if __name__ == '__main__':unittest.main()
