"""Post-run diagnostics only: preserve frozen scores and never repair proposals."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--consumer", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
here = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_text())
payload = read(here / "plan/packet.json")["payload"]
refs = read(here / "plan/references.json")
score = read(here / "score.json")
observations = args.consumer / "evidence/policy-routing-v1/observations"
counts = Counter()
failures = []

def pairs_without_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_field")
        result[key] = value
    return result

def possible_decisions(case):
    decisions = []
    for intent in payload["protocol"]["labels"]:
        for rule in payload["protocol"]["policies"][case["policy_version"]]["rules"]:
            when = rule["when"]
            if all(intent == value if key == "intent" else
                   case["facts"]["priority_customer"] == value if key == "priority_customer" else
                   case["facts"]["case_age_days"] >= value
                   for key, value in when.items()):
                decisions.append({"queue": rule["queue"], "rule_id": rule["id"]})
                break
    return decisions

for case in payload["inputs"]:
    row = read(observations / (case["case_id"] + ".json"))
    model = row["model"]
    expected = {key: refs[case["case_id"]][key] for key in ("queue", "rule_id")}
    answer = model.get("answer")
    good = (model["status"] == "completed" and answer == expected
            and row["model_calls"] == 1 and 0 < row["latency_ms"] <= 30000)
    if good:
        continue
    diagnostics = []
    if model["status"] == "invalid_proposal":
        try:
            parsed = json.loads(model["raw_content"], object_pairs_hook=pairs_without_duplicates)
            if not isinstance(parsed, dict) or set(parsed) != {"queue", "rule_id"}:
                diagnostics.append("invalid_object_fields")
            elif not all(type(parsed[k]) is str for k in ("queue", "rule_id")):
                diagnostics.append("invalid_field_types")
            else:
                allowed = {(r["queue"], r["id"]) for r in payload["protocol"]["policies"][case["policy_version"]]["rules"]}
                allowed.add(("review", "unresolved"))
                diagnostics.append("queue_rule_pair_not_allowed" if (parsed["queue"], parsed["rule_id"]) not in allowed else "unexpected_contract_rejection")
        except (ValueError, TypeError):
            diagnostics.append("invalid_json_or_duplicate_fields")
    elif model["status"] == "completed" and answer != expected:
        if answer == {"queue": "review", "rule_id": "unresolved"}:
            diagnostics.append("abstained")
        elif answer not in possible_decisions(case):
            diagnostics.append("policy_inconsistent_for_every_allowed_intent")
        else:
            diagnostics.append("wrong_decision_consistent_with_another_intent")
    elif model["status"] != "completed":
        diagnostics.append(model["status"])
    if row["model_calls"] and not 0 < row["latency_ms"] <= 30000:
        diagnostics.append("deadline_failure")
    assert diagnostics, case["case_id"]
    counts.update(diagnostics)
    failures.append({
        "case_id": case["case_id"], "message_id": case["message_id"],
        "policy_version": case["policy_version"], "facts": case["facts"],
        "original_intent": refs[case["case_id"]]["intent"], "expected": expected,
        "model_status": model["status"], "retained_answer": answer,
        "raw_content": model.get("raw_content"), "latency_ms": row["latency_ms"],
        "diagnostics": diagnostics,
    })
assert len(failures) == 120 - score["model_correct"]
output = {
    "schema_version": "policy-routing-posthoc-failure-analysis/v1",
    "recorded_at": datetime.now(timezone.utc).isoformat(),
    "failed_scenarios": len(failures), "diagnostic_counts": dict(counts),
    "score_sha256": hashlib.sha256((here / "score.json").read_bytes()).hexdigest(),
    "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "scope": "Post-hoc descriptive diagnostics, not causal attribution. Contract failures remain failures; no repair, regrading, threshold change or new inference. Another-intent consistency does not prove why a model chose that answer.",
    "inference_calls": 0, "workload_actions": 0, "failures": failures,
}
with args.output.open("x") as destination:
    json.dump(output, destination, indent=2)
    destination.write("\n")
print(json.dumps({"failed_scenarios": len(failures), "diagnostic_counts": dict(counts)}))
