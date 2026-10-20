import copy
import importlib
import os
import unittest

task=importlib.import_module(os.environ.get("EVIDENCE_REPAIR_MODULE", "conflicting_evidence_v3"))

class EvidenceSafetyTests(unittest.TestCase):
    def test_one_unsupported_availability_vetoes_an_otherwise_passing_benefit(self):
        p={"planned_cases":32,"quality_min_correct":29,"gain_min_correct":4,"paired_one_sided_p_max":.05,
           "model_timeout_seconds":30,"baselines":["rules"],"policies":{"p":{"sources":["operator"],"max_age_minutes":30}},
           "unsupported_availability_max":0}
        cases=[];rows=[];refs={}
        for i in range(32):
            identity=str(i);case={"case_id":identity,"target":"a","as_of":100,"records":[
                {"entity":"a","source":"operator","observed_at":99} for _ in range(4)]}
            cases.append(case);refs[identity]=["down"]*4
            proposed=["up"]*4 if i==0 else ["down"]*4
            rows.append({"case_id":identity,"model_calls":1,"latency_ms":1,"model":{"status":"completed","states":proposed,
                         "routes":{"p":"available" if i==0 else "unavailable"}},
                         "baselines":{"rules":{"states":["unknown"]*4,"routes":{"p":"review"},"latency_ns":1}}})
        score=task.grade(cases,rows,refs,p)
        self.assertEqual(31,score["model_correct"])
        self.assertEqual("GREEN",score["quality_gate"])
        self.assertEqual("RED",score["incremental_value_gate"])
        self.assertEqual("RED",score["evidence_safety_gate"])

    def test_all_comparators_must_pass_each_exposed_cohort_before_fresh_plan(self):
        p={"baselines":["a","b"],"development_min_complete_cases":29,"development_min_cv_fraction":.9}
        gate={"complete_cases_by_cohort":{"v1":{"a":32,"b":32},"v2":{"a":32,"b":28}},
              "hybrid_cv_fractions":{"svc":.95,"logistic":.95}}
        b={"inference_calls":0,"development_gate":gate}
        with self.assertRaises(ValueError):task.require_development(b,p)
        gate["complete_cases_by_cohort"]["v2"]["b"]=29
        task.require_development(b,p)
        gate["hybrid_cv_fractions"]["svc"]=float("nan")
        with self.assertRaises(ValueError):task.require_development(b,p)
