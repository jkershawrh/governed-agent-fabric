import copy
import unittest
import conflicting_evidence as task


class ConflictingEvidenceProducerTests(unittest.TestCase):
    def setUp(self):
        self.case = {"case_id": "fixture", "target": "a", "as_of": 100,
                     "records": [{"record_id": str(i), "entity": "a", "source": "operator",
                                  "observed_at": 90 + i, "text": "fixture"} for i in range(4)]}
        self.policy = {"sources": ["operator"], "max_age_minutes": 30}

    def test_oracle_handles_ties_unknown_exclusions_and_boundary(self):
        self.assertEqual("available", task.oracle(self.case, ["down", "down", "down", "up"], self.policy))
        self.case["records"][0]["observed_at"] = 93
        self.assertEqual("review", task.oracle(self.case, ["down", "down", "down", "up"], self.policy))
        self.case["records"][0]["source"] = "customer"
        self.assertEqual("review", task.oracle(self.case, ["down", "down", "down", "unknown"], self.policy))
        self.case["as_of"] = 124
        self.assertEqual("review", task.oracle(self.case, ["up"] * 4, self.policy))

    def test_reference_disagreements_preserved_and_not_dropped(self):
        author = {"fixture": ["up"] * 4}
        reviewer = {"fixture": {"states": ["down", "up", "up", "up"], "rationale": "Different assertion"}}
        refs, disagreements = task.reconcile([self.case], author, reviewer)
        self.assertIsNone(refs["fixture"])
        self.assertEqual(1, len(disagreements))
        self.assertEqual("up", disagreements[0]["author"])
        self.assertEqual("down", disagreements[0]["reviewer"])

    def test_missing_or_extra_review_cannot_be_scored(self):
        for reviewer in ({}, {"fixture": {"states": ["up"] * 3}}, {"extra": {"states": ["up"] * 4}}):
            with self.assertRaises(ValueError):
                task.reconcile([self.case], {"fixture": ["up"] * 4}, reviewer)

    def test_wrong_interpretation_cannot_pass_even_when_policy_masks_it(self):
        protocol = {"planned_cases": 1, "baselines": ["rules"], "quality_min_correct": 1,
                    "gain_min_correct": 1, "paired_one_sided_p_max": .05,
                    "policies": {"a": self.policy}, "model_timeout_seconds": 30}
        ref = {"fixture": ["up"] * 4}
        result = {"states": ["down", "up", "up", "up"], "routes": {"a": "available"}}
        row = {"case_id": "fixture", "model": dict(result, status="completed"),
               "model_calls": 1, "latency_ms": 1, "baselines": {"rules": dict(result, latency_ns=1)}}
        score = task.grade([self.case], [row], ref, protocol)
        self.assertEqual(0, score["model_correct"])
        self.assertEqual(0, score["policy_violations"])
        self.assertEqual("RED", score["quality_gate"])
        with self.assertRaises(ValueError):
            task.grade([self.case], [], ref, protocol)
