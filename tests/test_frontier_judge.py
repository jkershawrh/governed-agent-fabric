import unittest
from model_judge import build_reference_request
from model_judge_runner import prepare_transport_request

class FrontierIsolationTests(unittest.TestCase):
    def test_frontier_request_has_only_fresh_evidence_and_rubric(self):
        case={'case_id':'C13','task':'Assess quota','observations':[{'id':'C13.E01','value':{'cpu':'8'}}]}
        original=build_reference_request(case,'gpt-6-astra')
        request=prepare_transport_request({'api_profile':'openai_frontier','reasoning_effort':'high','reasoning_and_output_token_cap':8192},original)
        self.assertNotIn('temperature',request)
        self.assertNotIn('max_tokens',request)
        self.assertEqual(request['max_completion_tokens'],8192)
        self.assertFalse(request['store'])
        self.assertEqual(request['reasoning_effort'],'high')
        self.assertEqual(len(request['messages']),2)
        self.assertFalse(set(request)&{'tools','conversation','previous_response_id'})
        self.assertEqual(request['messages'],original['messages'])
        self.assertEqual(original['temperature'],0)
    def test_unrecognized_profile_refused(self):
        with self.assertRaises(ValueError):prepare_transport_request({'api_profile':'unknown'}, {})
    def test_legacy_compatible_profile_preserved(self):
        request={'model':'judge','temperature':0,'max_tokens':1536}
        self.assertEqual(prepare_transport_request({},request),request)
