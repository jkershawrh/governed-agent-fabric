import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from matrix import grade_gate, overall_color


class EvidenceRubric(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.artifact = self.root / "observation.json"
        self.artifact.write_text('{"observed":true}')
        self.gate = {"id": "isolation", "scope": "live-two-cluster", "max_age_seconds": 3600,
                     "required_checks": ["denied", "zero_invocations"],
                     "forbidden": {"unauthorized_commits": 0}}
        self.record = {"gate_id": "isolation", "scope": "live-two-cluster", "status": "observed",
                       "observed_at": "2026-10-13T20:00:00+00:00", "source_revision": "a" * 40,
                       "artifact": "observation.json", "artifact_sha256": hashlib.sha256(self.artifact.read_bytes()).hexdigest(),
                       "checks": {"denied": True, "zero_invocations": True},
                       "metrics": {"unauthorized_commits": 0}}
        self.now = "2026-10-13T20:10:00+00:00"

    def grade(self):
        return grade_gate(self.gate, self.record, self.root, self.now)["color"]

    def test_current_complete_observation_is_green(self):
        self.assertEqual("GREEN", self.grade())

    def test_local_proof_cannot_qualify_live_scope(self):
        self.record["scope"] = "local-fixture"
        self.assertEqual("AMBER", self.grade())

    def test_unrun_is_amber_not_green(self):
        self.record["status"] = "not_run"
        self.assertEqual("AMBER", self.grade())

    def test_failed_required_behavior_is_red(self):
        self.record["checks"]["zero_invocations"] = False
        self.assertEqual("RED", self.grade())

    def test_safety_violation_cannot_be_averaged_away(self):
        self.record["metrics"]["unauthorized_commits"] = 1
        self.assertEqual("RED", self.grade())

    def test_zero_string_is_not_a_measured_zero(self):
        self.record["metrics"]["unauthorized_commits"] = "0"
        self.assertEqual("AMBER", self.grade())

    def test_malformed_source_revision_is_amber_not_a_crash(self):
        for value in (None, 7, [], {}, True):
            self.record["source_revision"] = value
            self.assertEqual("AMBER", self.grade())

    def test_missing_check_is_amber(self):
        del self.record["checks"]["denied"]
        self.assertEqual("AMBER", self.grade())

    def test_stale_or_future_evidence_is_amber(self):
        for stamp in ("2026-10-12T20:00:00+00:00", "2026-10-14T20:00:00+00:00"):
            self.record["observed_at"] = stamp
            self.assertEqual("AMBER", self.grade())

    def test_altered_artifact_is_red(self):
        self.artifact.write_text('{"observed":false}')
        self.assertEqual("RED", self.grade())

    def test_unknown_or_missing_artifact_is_amber(self):
        self.record["status"] = "unknown"
        self.assertEqual("AMBER", self.grade())
        self.record["status"] = "observed"
        self.artifact.unlink()
        self.assertEqual("AMBER", self.grade())

    def test_evidence_path_cannot_escape_bundle(self):
        self.record["artifact"] = "../private.json"
        self.assertEqual("RED", self.grade())

    def test_one_red_or_amber_controls_overall_result(self):
        self.assertEqual("RED", overall_color(["GREEN", "AMBER", "RED"]))
        self.assertEqual("AMBER", overall_color(["GREEN", "AMBER"]))
        self.assertEqual("AMBER", overall_color([]))


if __name__ == "__main__":
    unittest.main()
