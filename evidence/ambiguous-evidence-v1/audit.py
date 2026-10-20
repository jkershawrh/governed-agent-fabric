"""Offline audit without importing either experiment's scorer or consumer runtime."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--consumer", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
here = Path(__file__).resolve().parent
fabric = here.parents[1]
consumer = args.consumer
obs = consumer / "evidence/ambiguous-evidence-v1/observations"
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
digest = lambda value: hashlib.sha256(canonical(value)).hexdigest()
norm = lambda text: " ".join(text.casefold().split())
packet = read(here / "plan/packet.json")
p = packet["payload"]
protocol, policy = p["protocol"], p["policy_contract"]
refs, score = read(here / "plan/references.json"), read(here / "score.json")
summary, pool = read(obs / "summary.json"), read(here / "candidate-pool.json")
ranking_path = consumer / "evidence/ambiguous-evidence-v1/ranking.json"
ranking = read(ranking_path)
checks = {}
public = read(consumer / "contracts/portable-pilot-issuer-v1.json")[p["issuer_id"]]
Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet["signature"]), canonical(p))
checks["signature"] = True
checks["committed_plan"] = all((here / "plan" / name).read_bytes() == subprocess.check_output(
    ["git", "show", "HEAD:evidence/ambiguous-evidence-v1/plan/" + name], cwd=fabric)
    for name in ("packet.json", "references.json"))
checks["source_pins"] = all(sha(root / name) == h and (root / name).read_bytes() == subprocess.check_output(
    ["git", "show", pin["revision"] + ":" + name], cwd=root)
    for root, pin in ((fabric, p["producer_source"]), (consumer, p["consumer_source"]))
    for name, h in pin["sha256"].items())
checks["identical_protocols_and_policy"] = all(
    read(root / "contracts/ambiguous-evidence-v1.json") == protocol
    and read(root / "contracts/policy-routing-v1.json") == policy
    and sha(root / "contracts/policy-routing-v1.json") == protocol["policy_contract_sha256"]
    for root in (fabric, consumer))
checks["plan_result_bindings"] = (read(obs / "packet.json") == packet
    and digest(packet) == summary["packet_sha256"] == score["packet_sha256"]
    and digest(refs) == p["reference_sha256"] and digest(pool) == p["pool_sha256"] == ranking["pool_sha256"]
    and sha(ranking_path) == p["ranking_sha256"]
    and summary["source_unchanged"] is True
    and summary["source_pin"]["sha256"] == p["consumer_source"]["sha256"] == ranking["source_pin"]["sha256"])
checks["artifact_manifest"] = (set(summary["artifact_sha256"]) ==
    {x.name for x in obs.iterdir() if x.is_file() and x.name != "summary.json"}
    and all(sha(obs / name) == h for name, h in summary["artifact_sha256"].items()))
source = fabric / "data/support-routing-v1"
checks["original_source_bytes"] = all(sha(source / name) == p["source_manifest"]["files"]["banking_data/" + name]["sha256"]
                                     for name in ("train.csv", "test.csv"))
train, test = (list(csv.DictReader((source / name).open())) for name in ("train.csv", "test.csv"))
prior = [case for name in ("support-routing-v1", "policy-routing-v1")
         for case in read(fabric / "evidence" / name / "plan/packet.json")["payload"]["inputs"]]
trainnorm, priornorm = ({norm(r["text"]) for r in rows} for rows in (train, prior))
training = [r for r in train if r["category"] in protocol["labels"]]
checks["training_986_original"] = len(training) == 986 and training == pool["training"] == p["training"]
seen, candidates, original, excluded = set(), [], {}, []
for row in test:
    if row["category"] not in protocol["labels"]:
        continue
    text, n = row["text"], norm(row["text"])
    h = hashlib.sha256(text.encode()).hexdigest()
    reason = "training_overlap" if n in trainnorm else "prior_exposure" if n in priornorm else "duplicate" if n in seen else None
    if reason:
        excluded.append({"text_sha256": h, "reason": reason})
        continue
    seen.add(n)
    identity = "ambiguous-" + h[:20]
    candidates.append({"case_id": identity, "text": text, "input_sha256": h})
    original[identity] = row["category"]
checks["fresh_pool_and_exclusions"] = (sorted(candidates, key=lambda r: r["case_id"]) == pool["candidates"]
    and sorted(excluded, key=lambda r: r["text_sha256"]) == pool["excluded"]
    and len(priornorm) == 132)
checks["complete_candidate_ranking"] = (len(ranking["rows"]) == len(candidates) ==
    len({r["case_id"] for r in ranking["rows"]})
    and {r["case_id"] for r in ranking["rows"]} == set(original)
    and all(type(r["margin"]) in (int, float) and math.isfinite(r["margin"]) and r["margin"] >= 0
            for r in ranking["rows"]))
by_id = {r["case_id"]: r for r in candidates}
checks["ranking_tie_binding"] = all(r["tie_break"] == hashlib.sha256(
    (protocol["experiment_id"] + "\0" + norm(by_id[r["case_id"]]["text"])).encode()).hexdigest()
    for r in ranking["rows"])
selected = [r["case_id"] for r in sorted(ranking["rows"], key=lambda r: (r["margin"], r["tie_break"]))[:48]]
checks["prospective_selection"] = selected == ranking["selected_ids"] == [r["case_id"] for r in p["inputs"]]
cv = ranking["cv_report"]
checks["cv_binding_and_fold_disjointness"] = (read(obs / "training-cv.json") == cv and digest(cv) == p["training_cv_sha256"]
    and cv["training_sha256"] == digest(training) and cv["training_rows"] == 986 and len(cv["folds"]) == 5
    and all(not (set(fold["train_groups"]) & set(fold["validation_groups"])) for fold in cv["folds"]))
checks["training_only_C_selection"] = all(cv["selected"][kind] == sorted(
    [r for r in cv["candidates"] if r["baseline"] == kind], key=lambda r: (-r["correct"], r["C"]))[0]["C"]
    for kind in ("tuned_svc", "tuned_logistic"))

def oracle(intent, facts):
    result = {}
    for version, spec in policy["policies"].items():
        if intent == "review":
            result[version] = {"queue": "review", "rule_id": "unresolved"}
            continue
        for rule in spec["rules"]:
            if all(intent == v if k == "intent" else facts["priority_customer"] == v if k == "priority_customer"
                   else facts["case_age_days"] >= v for k, v in rule["when"].items()):
                result[version] = {"queue": rule["queue"], "rule_id": rule["id"]}
                break
    return result

expected_refs = {}
for i, case in enumerate(p["inputs"]):
    index = i % 10
    facts = {"case_age_days": protocol["facts_assignment"]["case_age_days"][index],
             "priority_customer": index in protocol["facts_assignment"]["priority_indices"]}
    expected_refs[case["case_id"]] = {"intent": original[case["case_id"]], "facts": facts,
                                     "routes": oracle(original[case["case_id"]], facts)}
checks["original_intents_and_derived_references"] = expected_refs == refs
checks["input_binding_and_freshness"] = all(case["text"] == by_id[case["case_id"]]["text"]
    and case["facts"] == refs[case["case_id"]]["facts"]
    and case["input_sha256"] == digest({"text": case["text"], "facts": case["facts"]})
    and norm(case["text"]) not in trainnorm | priornorm for case in p["inputs"])
grid_path = consumer / "evidence/ambiguous-evidence-v1/policy-grid.json"
grid = read(grid_path)
checks["policy_grid_868"] = (len(grid["rows"]) == 434 and len({
    (r["intent"], r["facts"]["case_age_days"], r["facts"]["priority_customer"]) for r in grid["rows"]}) == 434
    and all(r["routes"] == oracle(r["intent"], r["facts"]) for r in grid["rows"])
    and sha(grid_path) == read(here / "policy-grid-check.json")["consumer_grid_sha256"])
rows = [read(obs / (case["case_id"] + ".json")) for case in p["inputs"]]
checks["denominator_48"] = len(rows) == len(refs) == summary["observed_cases"] == score["observed_cases"] == 48
checks["request_isolation_and_binding"] = True
checks["identity_and_token_budgets"] = True
checks["serial_timestamps_and_expiry"] = True
checks["stop_accounting"] = True
last, stopped, observed_calls, violations = None, None, 0, 0
details = []
for case, row in zip(p["inputs"], rows):
    request = read(obs / (case["case_id"] + "-request.json"))
    body = request["request_body"]
    examples = row["retrieved_training_examples"]
    checks["request_isolation_and_binding"] &= (
        set(case) == {"case_id", "text", "facts", "input_sha256"}
        and json.loads(body["messages"][1]["content"]) == {"customer_message": case["text"], "labeled_training_examples": examples}
        and len(examples) == 6 and all(x in training for x in examples)
        and body["messages"][0] == {"role": "system", "content": protocol["system_message"] + "\nCategory definitions: " + json.dumps(protocol["labels"])}
        and request["request_sha256"] == digest(body)
        and row["input_sha256"] == request["input_sha256"] == case["input_sha256"]
        and body["model"] == p["profile"]["model"] and body["max_tokens"] == 128
        and body["temperature"] == 0 and body["seed"] == 0 and body["stream"] is False
        and body["response_format"]["json_schema"]["schema"] == {
            "type": "object", "additionalProperties": False, "required": ["intent"],
            "properties": {"intent": {"type": "string", "enum": list(protocol["labels"]) + ["review"]}}})
    start, end = (datetime.fromisoformat(x) for x in (request["started_at"], row["finished_at"]))
    checks["serial_timestamps_and_expiry"] &= (datetime.fromisoformat(p["created_at"]) <= start <= end < datetime.fromisoformat(p["expires_at"])
                                              and (last is None or start >= last))
    last = end
    model = row["model"]
    attempted = int(stopped is None)
    checks["stop_accounting"] &= row["model_calls"] == request["attempt"] == attempted
    if stopped is not None:
        checks["stop_accounting"] &= model["status"] == "unrun" and model["reason"] == stopped
    elif model["status"] == "mechanical_error":
        stopped = model["reason"]
    observed_calls += attempted
    if model["status"] in ("completed", "invalid_proposal"):
        usage = model["usage"]
        checks["identity_and_token_budgets"] &= (
            model["reported_model"] == p["profile"]["model"]
            and model["reported_system_fingerprint"] == p["profile"]["system_fingerprint"]
            and all(type(usage[k]) is int and usage[k] >= 0 for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
            and usage["completion_tokens"] <= 128 and usage["prompt_tokens"] + usage["completion_tokens"] == usage["total_tokens"])
    if model["status"] == "completed":
        checks["identity_and_token_budgets"] &= json.loads(model["raw_content"]) == {"intent": model["intent"]}
        violations += int(model["routes"] != oracle(model["intent"], case["facts"]))
    ref = refs[case["case_id"]]
    good = (model["status"] == "completed" and model["intent"] == ref["intent"] and model["routes"] == ref["routes"]
            and row["model_calls"] == 1 and 0 < row["latency_ms"] <= 30000)
    baseline_good = {}
    for name in protocol["baselines"]:
        baseline = row["baselines"][name]
        violations += int(baseline["routes"] != oracle(baseline["intent"], case["facts"]))
        baseline_good[name] = (baseline["intent"] == ref["intent"] and baseline["routes"] == ref["routes"]
                               and type(baseline["latency_ns"]) is int and 0 <= baseline["latency_ns"] <= 30_000_000_000)
    details.append({"case_id": row["case_id"], "expected_intent": ref["intent"], "model_correct": good, "baselines": baseline_good})
checks["call_totals"] = observed_calls == summary["model_calls"] == score["model_calls"] and stopped == summary["stop_reason"]
checks["zero_actions_no_retries"] = summary["retries"] == 0 and all(
    r["workload_actions"] == 0 and r["production_qualified"] is False and r["authorizes_execution"] is False for r in rows)
checks["policy_enforcement"] = violations == score["policy_violations"] == 0 and score["policy_enforcement_gate"] == "GREEN"
checks["per_case_scores"] = details == score["per_case"]
correct = sum(r["model_correct"] for r in details)
comparisons = {}
for name in protocol["baselines"]:
    wins = sum(r["model_correct"] and not r["baselines"][name] for r in details)
    losses = sum(not r["model_correct"] and r["baselines"][name] for r in details)
    n = wins + losses
    pv = sum(math.comb(n, k) for k in range(wins, n + 1)) / 2**n if n else 1.
    comparisons[name] = {"correct": sum(r["baselines"][name] for r in details),
                         "model_only_correct": wins, "baseline_only_correct": losses, "net_gain": wins - losses,
                         "one_sided_p": pv, "benefit_met": wins - losses >= 4 and pv <= .05}
checks["paired_comparisons"] = comparisons == score["comparisons"]
quality = correct >= 44
value = ("GREEN" if quality and not violations and all(x["benefit_met"] for x in comparisons.values())
         else "RED" if not quality or violations or any(x["net_gain"] < 0 for x in comparisons.values()) else "AMBER")
checks["gates"] = (score["model_correct"] == correct and score["quality_gate"] == ("GREEN" if quality else "RED")
                   and score["incremental_value_gate"] == value and score["business_value_gate"] == "AMBER")
checks["flags"] = all(r["production_qualified"] is False and r["authorizes_execution"] is False
                     for r in (p, score, summary))
failed = [name for name, passed in checks.items() if not passed]
assert not failed, failed
p95 = lambda values: sorted(values)[math.ceil(.95 * len(values)) - 1] if values else None
resources = {"model_workflow_p95_ms": p95([r["latency_ms"] for r in rows if r["model_calls"]]),
             "baseline_p95_ms": {n: p95([r["baselines"][n]["latency_ns"] / 1e6 for r in rows]) for n in protocol["baselines"]},
             "training_cv_ms": summary["training_cv_ms"], "baseline_fit_ms": summary["baseline_fit_ms"],
             "verified_usage_responses": sum("usage" in r["model"] for r in rows),
             "tokens": {k: sum(r["model"].get("usage", {}).get(k, 0) for r in rows)
                        for k in ("prompt_tokens", "completion_tokens", "total_tokens")}}
output = {"schema_version": "ambiguous-evidence-audit/v1", "audited_at": datetime.now(timezone.utc).isoformat(),
          "all_checks_passed": True, "checks": checks, "resources": resources,
          "script_sha256": sha(Path(__file__)), "model_correct": correct, "comparisons": comparisons,
          "inference_calls": 0, "workload_actions": 0,
          "scope": "Independent offline recomputation of retained evidence. CV/ranking numerical replay is separate. No provider attestation, human ambiguity adjudication, production qualification or ROI inference."}
with args.output.open("x") as handle:
    json.dump(output, handle, indent=2)
    handle.write("\n")
print(json.dumps({"checks_passed": len(checks), "resources": resources}))
