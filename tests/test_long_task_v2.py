import unittest
from long_task_request_v2 import build_request
from long_task_request import validate_structure
class LongTaskV2Tests(unittest.TestCase):
 def test_schema_enforces_reference_field_and_known_ids(self):
  body=build_request({'facts':{'D01':{'available':True}}},'model')
  schema=body['response_format']['json_schema']['schema'];finding=schema['properties']['findings']['items']
  self.assertEqual(finding['required'],['evidence_ids','summary'])
  self.assertEqual(finding['properties']['evidence_ids']['items']['enum'],['D01'])
  self.assertFalse(finding['additionalProperties'])
 def test_acceptance_length_budget_not_relaxed(self):
  self.assertEqual(build_request({'facts':{'D01':{}}},'model')['max_tokens'],384)
 def test_original_reference_validator_still_rejects_wrong_field(self):
  out={'assessment':'unknown','findings':[{'evidence_id':'D01','summary':'x'}]*3,'unknowns':[],'recommended_next_action':'Review'}
  self.assertFalse(validate_structure(out,['D01']))

class ReliabilityProtocolIntegrity(unittest.TestCase):
 def test_repair_keeps_numerical_acceptance_bounds(self):
  import json
  from pathlib import Path
  root=Path(__file__).resolve().parents[1]/'contracts'
  baseline=json.loads((root/'long-task-reliability-protocol.json').read_text())
  fields=('trials_per_site','minimum_prompt_tokens','minimum_completion_tokens','max_completion_tokens','maximum_context_tokens','request_deadline_seconds','latency_acceptance_seconds','request_start_spacing_seconds','automatic_retries')
  for revision in ('v2','v3','v4','v5'):
   candidate=json.loads((root/('long-task-reliability-protocol-'+revision+'.json')).read_text())
   for field in fields:self.assertEqual(candidate[field],baseline[field],(revision,field))
