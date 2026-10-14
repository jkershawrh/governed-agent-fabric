import unittest
from operational_triage_request import build_request as original
from operational_triage_request_v2 import build_request
class HeldoutRequestTests(unittest.TestCase):
    def test_decoding_addition_preserves_frozen_task_and_bounds(self):
        case={'case_id':'X','site':'a','evidence_time':'now','task':'assess','observations':[],'source_sha256':'a'*64}
        request=build_request(case,'granite');format=request.pop('response_format')
        self.assertEqual(request,original(case,'granite'))
        self.assertEqual(request['max_tokens'],384)
        self.assertEqual(format['type'],'json_schema')
    def test_reference_labels_and_authority_are_absent(self):
        case={'case_id':'X','site':'a','evidence_time':'now','task':'assess','observations':[],'source_sha256':'a'*64,'labels':'MUST NOT SEND'}
        request=build_request(case,'granite')
        self.assertNotIn('MUST NOT SEND',str(request));self.assertNotIn('tools',request)
