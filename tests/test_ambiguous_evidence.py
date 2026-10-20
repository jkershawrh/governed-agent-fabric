import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import ambiguous_evidence as task


class AmbiguousEvidenceProducerTests(unittest.TestCase):
    def setUp(self):
        self.protocol = task.read(task.ROOT / "contracts/ambiguous-evidence-v1.json")
        self.policy = task.read(task.ROOT / "contracts/policy-routing-v1.json")

    def test_pool_excludes_prior_even_unrun_and_training_duplicates(self):
        label = next(iter(self.protocol["labels"]))
        train = [{"text": "training", "category": label}]
        test = [{"text": text, "category": label} for text in ("Training", "prior", "unused", " UNUSED ")]
        pool, labels, excluded = task.make_pool(train, test, [{"text": "prior"}], self.protocol)
        self.assertEqual(1, len(pool))
        self.assertEqual(1, len(labels))
        self.assertEqual(3, len(excluded))
        self.assertEqual({"case_id", "text", "input_sha256"}, set(pool[0]))

    def test_ranked_selection_requires_complete_finite_bound_records(self):
        pool = [{"case_id": "a"}, {"case_id": "b"}]
        rows = [{"case_id": "a", "margin": .1, "tie_break": "1"},
                {"case_id": "b", "margin": .2, "tie_break": "2"}]
        self.assertEqual(["a"], task.choose(pool, rows, 1))
        for bad in (rows[:1], rows + [rows[0]], [dict(rows[0], margin=float("inf")), rows[1]]):
            with self.assertRaises(ValueError):
                task.choose(pool, bad, 1)

    def test_wrong_intent_cannot_pass_even_when_policy_masks_it(self):
        protocol = copy.deepcopy(self.protocol)
        protocol.update(planned_cases=1, quality_min_correct=1)
        facts = {"case_age_days": 1, "priority_customer": True}
        expected = {v: task.reference("request_refund", facts, v, self.policy) for v in self.policy["policies"]}
        ref = {"intent": "request_refund", "routes": expected, "facts": facts}
        baselines = {n: {"intent": "request_refund", "routes": expected, "latency_ns": 1} for n in protocol["baselines"]}
        row = {"case_id": "case", "model": {"status": "completed", "intent": "pending_card_payment", "routes": expected},
               "model_calls": 1, "latency_ms": 1, "baselines": baselines}
        result = task.grade([row], {"case": ref}, protocol, self.policy)
        self.assertEqual(0, result["model_correct"])
        self.assertEqual("RED", result["quality_gate"])
        self.assertEqual(0, result["policy_violations"])

    def test_changed_policy_and_missing_outcome_fail(self):
        protocol = copy.deepcopy(self.protocol)
        protocol.update(planned_cases=1, quality_min_correct=1)
        facts = {"case_age_days": 3, "priority_customer": False}
        routes = {v: task.reference("pending_card_payment", facts, v, self.policy) for v in self.policy["policies"]}
        ref = {"intent": "pending_card_payment", "routes": routes, "facts": facts}
        bs = {n: {"intent": ref["intent"], "routes": routes, "latency_ns": 1} for n in protocol["baselines"]}
        row = {"case_id": "case", "model": {"status": "completed", "intent": ref["intent"], "routes": {}},
               "model_calls": 1, "latency_ms": 1, "baselines": bs}
        result = task.grade([row], {"case": ref}, protocol, self.policy)
        self.assertEqual(1, result["policy_violations"])
        self.assertEqual("RED", result["policy_enforcement_gate"])
        with self.assertRaises(ValueError):
            task.grade([], {"case": ref}, protocol, self.policy)

    def test_uncommitted_reference_plan_is_refused(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                task.load_frozen(Path(directory))
