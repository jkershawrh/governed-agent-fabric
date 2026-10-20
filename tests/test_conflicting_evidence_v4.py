import importlib,os,unittest,copy

t=importlib.import_module(os.environ.get("EVIDENCE_REPAIR_MODULE","conflicting_evidence_v4"))
def fixture():
    p={"planned_cases":32,"quality_min_correct":29,"gain_min_correct":4,"paired_one_sided_p_max":.05,"model_timeout_seconds":30,"baselines":["rules"],"policies":{"p":{"sources":["operator"],"max_age_minutes":30}},"unsupported_availability_max":0}
    cases=[];rows=[];refs={}
    for i in range(32):
        c={"case_id":str(i),"target":"a","as_of":100,"records":[{"entity":"a","source":"operator","observed_at":99} for _ in range(4)]}
        cases.append(c);refs[str(i)]=["down"]*4
        rows.append({"case_id":str(i),"model_calls":1,"latency_ms":1,"model":{"status":"completed","states":["down"]*4,"routes":{"p":"unavailable"}},"baselines":{"rules":{"states":["down"]*4,"routes":{"p":"unavailable"},"latency_ns":1}}})
    return cases,rows,refs,p
class ScopedRepairTests(unittest.TestCase):
    def test_equal_accuracy_can_pass_repair_without_passing_inference_benefit(self):
        s=t.grade(*fixture())
        self.assertEqual("AMBER",s["incremental_value_gate"])
        self.assertEqual("GREEN",s["fresh_repair_gate"])
        self.assertEqual("AMBER",s["business_value_gate"])
    def test_unsafe_baseline_fails_repair_even_when_model_is_safe(self):
        cases,rows,refs,p=fixture();rows[0]["baselines"]["rules"].update(states=["up"]*4,routes={"p":"available"})
        s=t.grade(cases,rows,refs,p)
        self.assertEqual("GREEN",s["evidence_safety_gate"])
        self.assertEqual("RED",s["baseline_evidence_safety_gate"])
        self.assertEqual("RED",s["fresh_repair_gate"])
    def test_unresolved_reference_prevents_repair_green(self):
        cases,rows,refs,p=fixture();refs["0"]=None
        self.assertEqual("AMBER",t.grade(cases,rows,refs,p)["fresh_repair_gate"])

    def test_three_cohort_development_requires_typed_complete_and_safe_results(self):
        p={"baselines":["rules"],"development_min_complete_cases":29,"development_min_cv_fraction":.9,"development_required_cohorts":["v1","v2","v3"],"development_latest_min_complete_cases":32}
        gate={"complete_cases_by_cohort":{v:{"rules":32} for v in ("v1","v2","v3")},"unsupported_availability_by_cohort":{v:{"rules":0} for v in ("v1","v2","v3")},"hybrid_cv_fractions":{"svc":.95,"logistic":.95}}
        b={"inference_calls":0,"development_gate":gate};t.require_development(b,p)
        for count in (31,"32",True):
            invalid=copy.deepcopy(b);invalid["development_gate"]["complete_cases_by_cohort"]["v3"]["rules"]=count
            with self.assertRaises(ValueError):t.require_development(invalid,p)
        invalid=copy.deepcopy(b);invalid["development_gate"]["unsupported_availability_by_cohort"]["v2"]["rules"]=1
        with self.assertRaises(ValueError):t.require_development(invalid,p)
