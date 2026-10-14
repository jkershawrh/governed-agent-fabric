import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker


class ContractTests(unittest.TestCase):
    def setUp(self):
        schema = json.loads(Path("contracts/observation.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def test_unrun_gate_does_not_require_fabricated_observations(self):
        self.validator.validate({"gate_id": "grid-failover", "scope": "live-two-cluster", "status": "not_run"})

    def test_claimed_observation_requires_source_and_artifact_binding(self):
        errors = list(self.validator.iter_errors({"gate_id": "grid-failover", "scope": "live-two-cluster", "status": "observed"}))
        self.assertTrue(errors)

    def test_secrets_and_unexpected_fields_are_rejected(self):
        errors = list(self.validator.iter_errors({"gate_id": "x", "scope": "local", "status": "not_run", "token": "sensitive"}))
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
