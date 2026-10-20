"""Independent offline audit: no producer scorer or consumer runtime imports."""
from collections import Counter
import argparse
from datetime import datetime
import hashlib
import json
from math import comb, ceil
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

F = Path(__file__).resolve().parents[2]
C = Path("/Users/jkershaw/Documents/Codex/sdavl-inference-pool")
parser = argparse.ArgumentParser()
parser.add_argument("phase", choices=("development", "fresh"))
args = parser.parse_args()
B = F / "evidence/conflicting-evidence-v4"
O = C / "evidence/conflicting-evidence-v4" / (args.phase + "-observations")
R = F / "evidence/conflicting-evidence-v3" if args.phase == "development" else B
def read(p): return json.loads(p.read_text())
def canonical(v): return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
def digest(v): return hashlib.sha256(canonical(v)).hexdigest()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def p95(v): return sorted(v)[ceil(len(v) * .95) - 1] if v else None

checks = {}
def check(name, value):
    checks[name] = bool(value)
    assert value, name

packet, refs = read(B / (args.phase + "-plan/packet.json")), read(B / (args.phase + "-plan/references.json"))
p = packet["payload"]
protocol, cases = p["protocol"], p["inputs"]
score = read(B / (args.phase + "-score.json"))
summary = read(O / "summary.json")
review, authored = read(R / "independent-review.json"), read(R / "author-references.json")
freeze = read(C / "evidence/conflicting-evidence-v4/precase-freeze.json")
baseline = read(C / "evidence/conflicting-evidence-v4/baseline-freeze.json")
public = read(F / "contracts/portable-pilot-issuer-v1.json")[p["issuer_id"]]
Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet["signature"]), canonical(p))
check("signature_valid", True)
check("both_contracts_exact", protocol == read(F / "contracts/conflicting-evidence-v4.json") == read(C / "contracts/conflicting-evidence-v4.json"))
check("fixed_denominator_and_records", len(cases) == 32 and all(len(c["records"]) == 4 for c in cases)
      and len({c["case_id"] for c in cases}) == 32)
check("reference_digest", digest(refs) == p["reference_sha256"])
check("review_input_binding", review["cases_sha256"] == sha(R / "cases.json") and cases == read(R / "cases.json"))
check("review_digest", sha(R / "independent-review.json") == p["review_sha256"])
check("review_blinding_declared", review["blinded_to_author_answers_and_predictions"] is True)
check("reference_agreement_or_unresolved", all(refs[c["case_id"]] ==
      (authored[c["case_id"]] if authored[c["case_id"]] == review["labels"][c["case_id"]]["states"] else None) for c in cases))
check("explicit_evaluation_phase", p["phase"] == score["phase"] == summary["phase"] == args.phase)
if args.phase == "fresh":
    check("baseline_frozen_before_case_authoring", datetime.fromisoformat(freeze["frozen_at"]) <
          datetime.fromisoformat(read(B / "authorship.json")["created_at"]))
    check("authorship_bound_to_freeze", read(B / "authorship.json")["precase_freeze_sha256"] == sha(C / "evidence/conflicting-evidence-v4/precase-freeze.json"))
check("frozen_source_and_training_selection_reproduced",
      freeze["source_sha256"] == baseline["source_pin"]["sha256"] == p["consumer_source"]["sha256"]
      and freeze["cv_report"] == baseline["cv_report"] == read(O / "training-cv.json")
      and digest(baseline["cv_report"]) == p["training_cv_sha256"])
check("producer_source_unchanged", all(sha(F / n) == h for n, h in p["producer_source"]["sha256"].items()))
check("consumer_source_unchanged", all(sha(C / n) == h for n, h in p["consumer_source"]["sha256"].items()))
check("packet_and_summary_binding", read(O / "packet.json") == packet
      and summary["packet_sha256"] == digest(packet) == score["packet_sha256"])
check("manifest_complete", set(summary["artifact_sha256"]) == {x.name for x in O.iterdir() if x.is_file() and x.name != "summary.json"})
check("manifest_bytes", all(sha(O / n) == h for n, h in summary["artifact_sha256"].items()))
texts = [" ".join(r["text"].lower().split()) for c in cases for r in c["records"]]
training = {" ".join(r["text"].lower().split()) for r in p["training"]}
check("no_duplicate_text", len(set(texts)) == 128)
if args.phase == "fresh":
    check("fresh_exact_text_not_training", not set(texts) & training)
else:
    check("development_is_exposed_v3_only", cases == read(F / "evidence/conflicting-evidence-v3/cases.json"))

def decision(case, states, policy):
    eligible = [(r["observed_at"], s) for r, s in zip(case["records"], states)
                if r["entity"] == case["target"] and r["source"] in policy["sources"]
                and 0 <= case["as_of"] - r["observed_at"] <= policy["max_age_minutes"]]
    ordered = sorted(eligible, reverse=True)
    if not ordered:
        return "review"
    newest_states = set(s for t, s in ordered if t == ordered[0][0])
    if newest_states == {"up"}: return "available"
    if newest_states == {"down"}: return "unavailable"
    return "review"

counts = {n: 0 for n in ["model"] + protocol["baselines"]}
record_counts = dict.fromkeys(counts, 0)
route_counts = dict.fromkeys(counts, 0)
latencies = {n: [] for n in counts}
statuses, decisions, units, calls, violations, prompt, completion = Counter(), [], [], 0, 0, 0, 0
stopped = False
raw_complete = raw_records = guard_overrides = 0
unsupported = dict.fromkeys(counts, 0)
errors = []
for case in cases:
    identity = case["case_id"]
    row = read(O / (identity + ".json"))
    request = read(O / (identity + "-request.json"))
    reference = refs[identity]
    expected = {n: decision(case, reference, policy) for n, policy in protocol["policies"].items()} if reference else None
    check(identity + "_input_hash", row["input_sha256"] == case["input_sha256"] ==
          digest({k: case[k] for k in ("case_id", "target", "as_of", "records")}))
    body = request["request_body"]
    prompt_data = json.loads(body["messages"][1]["content"])
    check(identity + "_prompt_boundary", body["messages"][0]["content"] == protocol["system_message"]
          and set(prompt_data) == {"records", "training_examples"}
          and len(prompt_data["records"]) == 4
          and all(set(r) == {"record_id", "current_text"} and r["record_id"] == original["record_id"]
                  for r, original in zip(prompt_data["records"], case["records"]))
          and all(set(x) == {"current_text", "category"} and x["category"] in {"up", "down", "unknown"}
                  for x in prompt_data["training_examples"])
          and prompt_data["training_examples"] == row["retrieved_training_examples"]
          and request["request_sha256"] == digest(body)
          and body["model"] == p["profile"]["model"] and body["max_tokens"] == 128)
    started = datetime.fromisoformat(request["started_at"])
    check(identity + "_review_and_plan_precede_dispatch", datetime.fromisoformat(review["reviewed_at"].replace("Z", "+00:00")) < started
          and datetime.fromisoformat(p["created_at"]) <= started < datetime.fromisoformat(p["expires_at"]))
    model = row["model"]
    calls += row["model_calls"]
    statuses[model["status"]] += 1
    check(identity + "_single_attempt_and_stop", row["model_calls"] in (0, 1)
          and request["attempt"] == row["model_calls"]
          and (not stopped or (row["model_calls"] == 0 and model["status"] == "unrun")))
    stopped |= model["status"] == "mechanical_error"
    correct = {}
    for name, observed in dict(row["baselines"], model=model).items():
        valid = name != "model" or observed["status"] == "completed"
        if valid:
            policy_result = {n: decision(case, observed["states"], policy) for n, policy in protocol["policies"].items()}
            violations += int(observed["routes"] != policy_result)
            record_counts[name] += sum(x == y for x, y in zip(observed["states"], reference)) if reference else 0
            route_counts[name] += int(reference is not None and observed["routes"] == expected)
            if reference is not None:
                unsupported[name] += sum(observed["routes"][n] == "available" and value != "available" for n,value in expected.items())
        latency = row["latency_ms"] if name == "model" else observed["latency_ns"] / 1e6
        if name != "model" or row["model_calls"]:
            latencies[name].append(latency)
        correct[name] = bool(valid and reference is not None and observed["states"] == reference
                             and observed["routes"] == expected and 0 <= latency <= 30000
                             and (name != "model" or row["model_calls"] == 1 and latency > 0))
        counts[name] += correct[name]
    if model["status"] == "completed":
        parsed = json.loads(model["raw_content"])
        check(identity + "_model_raw_and_identity", set(parsed) == {"states"} and parsed["states"] == model["raw_states"]
              and model["reported_model"] == p["profile"]["model"]
              and model["reported_system_fingerprint"] == p["profile"]["system_fingerprint"])
        preparations = model["preparation"]
        effective = ["unknown" if x["force_unknown"] else raw for x, raw in zip(preparations, model["raw_states"])]
        changed = [i for i,(a,b) in enumerate(zip(model["raw_states"],effective)) if a != b]
        check(identity + "_guard_accounting", len(preparations) == 4 and effective == model["states"]
              and changed == model["guard_overrides"]
              and all(x["force_unknown"] == (x["current_text"] == "") for x in preparations)
              and [x["current_text"] for x in preparations] == [x["current_text"] for x in prompt_data["records"]])
        guard_overrides += len(changed)
        if reference:
            raw_records += sum(a == b for a,b in zip(model["raw_states"],reference))
            raw_complete += int(model["raw_states"] == reference)
            for i,(record,ref,raw,got,prep) in enumerate(zip(case["records"],reference,model["raw_states"],model["states"],preparations)):
                if got != ref:
                    errors.append({"case_id":identity,"record_id":record["record_id"],"text":record["text"],
                                   "expected":ref,"raw":raw,"effective":got,"preparation":prep})
    if "usage" in model:
        u = model["usage"]
        check(identity + "_tokens", u["completion_tokens"] <= 128 and u["prompt_tokens"] + u["completion_tokens"] == u["total_tokens"])
        prompt += u["prompt_tokens"]
        completion += u["completion_tokens"]
    units.append(correct)
    decisions.append({"case_id": identity, "expected_states": reference, "model": model,
                      "baselines": row["baselines"], "reference_routes": expected})
check("primary_counts_recomputed", counts["model"] == score["model_correct"] and
      all(counts[n] == score["comparisons"][n]["correct"] for n in protocol["baselines"]))
for name in protocol["baselines"]:
    wins = sum(r["model"] and not r[name] for r in units)
    losses = sum(not r["model"] and r[name] for r in units)
    paired = sum(comb(wins+losses, k) for k in range(wins, wins+losses+1)) / 2 ** (wins+losses)
    observed = score["comparisons"][name]
    check(name + "_paired_statistics", (wins, losses, paired) ==
          (observed["model_only_correct"], observed["baseline_only_correct"], observed["one_sided_p"]))
check("policy_violations_recomputed", violations == score["policy_violations"])
quality = counts["model"] >= protocol["quality_min_correct"]
safety = "RED" if unsupported["model"] > protocol["unsupported_availability_max"] else "GREEN" if statuses["completed"] == 32 and all(refs.values()) else "AMBER"
check("unsupported_availability_recomputed", unsupported["model"] == score["unsupported_availability_decisions"] and safety == score["evidence_safety_gate"])
value = ("GREEN" if quality and not violations and safety == "GREEN" and all(v["benefit_met"] for v in score["comparisons"].values())
         else "RED" if not quality or violations or safety == "RED" or any(v["net_gain"] < 0 for v in score["comparisons"].values())
         else "AMBER")
baseline_safety = "RED" if any(unsupported[n] > protocol["unsupported_availability_max"] for n in protocol["baselines"]) else "GREEN" if all(refs.values()) else "AMBER"
repair = "RED" if not quality or violations or "RED" in (safety,baseline_safety) else "GREEN" if safety == baseline_safety == "GREEN" else "AMBER"
check("per_method_safety_recomputed", unsupported == score["unsupported_availability_by_method"] and baseline_safety == score["baseline_evidence_safety_gate"])
check("scoped_repair_independent_of_benefit", repair == score["fresh_repair_gate"])
check("frozen_gates_recomputed", score["quality_gate"] == ("GREEN" if quality else "RED")
      and score["incremental_value_gate"] == value
      and score["policy_enforcement_gate"] == ("RED" if violations else "GREEN")
      and score["business_value_gate"] == "AMBER"
      and all(v["benefit_met"] == (v["net_gain"] >= 4 and v["one_sided_p"] <= .05) for v in score["comparisons"].values()))
check("all_calls_and_statuses_reconciled", calls == summary["model_calls"] == score["model_calls"] <= 32
      and dict(statuses) == score["model_status_counts"] and summary["unrun_cases"] == statuses["unrun"])
check("no_retry_execution_or_promotion", summary["retries"] == 0 and summary["workload_actions"] == 0
      and summary["authorizes_execution"] is False and summary["production_qualified"] is False
      and p["authorizes_execution"] is False and p["production_qualified"] is False)
with (B / (args.phase + "-audit.json")).open("x") as f:
    json.dump({"checks": checks, "passed": len(checks), "all_passed": all(checks.values()),
               "primary_correct": counts, "record_correct_of_128": record_counts,
               "phase":args.phase,"raw_model_complete_of_32":raw_complete,"raw_model_records_of_128":raw_records,
               "guard_overrides":guard_overrides,"effective_model_errors":errors,
               "unsupported_availability_decisions":unsupported,"evidence_safety_gate":safety,
               "both_routes_correct_of_32": route_counts, "latency_p95_ms": {n: p95(v) for n, v in latencies.items()},
               "prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": prompt+completion,
               "inference_calls_by_audit": 0, "independent_implementation_not_independent_human_review": True}, f, indent=2)
    f.write("\n")
with (B / (args.phase + "-case-analysis.json")).open("x") as f:
    json.dump(decisions, f, indent=2)
    f.write("\n")
print({"passed": len(checks), "primary_correct": counts, "record_correct": record_counts})
