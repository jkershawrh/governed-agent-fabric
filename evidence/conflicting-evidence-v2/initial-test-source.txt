import unittest
import conflicting_evidence_v2 as task


class EvidenceRepairProducerTests(unittest.TestCase):
    def test_policy_oracle_retains_tie_and_unknown_veto(self):
        case = {"target": "a", "as_of": 100, "records": [
            {"entity": "a", "source": "operator", "observed_at": 99} for _ in range(4)]}
        p = {"sources": ["operator"], "max_age_minutes": 30}
        self.assertEqual("review", task.oracle(case, ["up", "up", "down", "up"], p))
        self.assertEqual("review", task.oracle(case, ["up", "up", "unknown", "up"], p))

    def test_reference_disagreement_is_unresolved_not_relabelled(self):
        case = {"case_id": "a", "records": [{"record_id": str(i)} for i in range(4)]}
        refs, disagreements = task.reconcile([case], {"a": ["up"] * 4},
                                            {"a": {"states": ["unknown"] + ["up"] * 3}})
        self.assertIsNone(refs["a"])
        self.assertEqual(1, len(disagreements))

    def test_weak_development_baseline_blocks_fresh_plan(self):
        p = {"development_min_complete_cases": 29, "development_min_cv_fraction": .85}
        b = {"inference_calls": 0, "development_gate": {"rules_complete_cases": 28,
             "hybrid_cv_fractions": {"svc": .95, "logistic": .95}}}
        with self.assertRaises(ValueError):
            task.require_development(b, p)
        b["development_gate"]["rules_complete_cases"] = 32
        task.require_development(b, p)
        b["development_gate"]["hybrid_cv_fractions"]["svc"] = .8
        with self.assertRaises(ValueError):
            task.require_development(b, p)
