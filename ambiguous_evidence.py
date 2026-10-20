"""Fresh uncertainty-selected intent evaluation with separate deterministic policy."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import policy_routing
from portable_workflow import signing_key
from proxy_inference import validate_profile

ROOT = Path(__file__).resolve().parent
canonical, digest, file_sha, read, write_new = (policy_routing.canonical, policy_routing.digest,
                                              policy_routing.file_sha, policy_routing.read, policy_routing.write_new)
norm = policy_routing.normalized
SOURCE = list(dict.fromkeys(["ambiguous_evidence.py", "contracts/ambiguous-evidence-v1.json",
                            "evidence/policy-routing-v1/plan/packet.json"] + policy_routing.SOURCE))


def source_pin():
    hashes = {}
    for name in SOURCE:
        raw = (ROOT / name).read_bytes()
        if raw != subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT):
            raise ValueError("Uncommitted producer source: " + name)
        hashes[name] = hashlib.sha256(raw).hexdigest()
    return {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "sha256": hashes}


def make_pool(train, test, prior, protocol):
    trainnorm, priornorm = ({norm(r["text"]) for r in records} for records in (train, prior))
    seen, candidates, labels, excluded = set(), [], {}, []
    for row in test:
        if row["category"] not in protocol["labels"]:
            continue
        text = row["text"]
        normalized = norm(text)
        h = hashlib.sha256(text.encode()).hexdigest()
        reason = ("training_overlap" if normalized in trainnorm else "prior_exposure" if normalized in priornorm
                  else "duplicate" if normalized in seen else None)
        if reason:
            excluded.append({"text_sha256": h, "reason": reason})
            continue
        seen.add(normalized)
        identity = "ambiguous-" + h[:20]
        candidates.append({"case_id": identity, "text": text, "input_sha256": h})
        labels[identity] = row["category"]
    return sorted(candidates, key=lambda r: r["case_id"]), labels, sorted(excluded, key=lambda r: r["text_sha256"])


def pool_data():
    protocol = read(ROOT / "contracts/ambiguous-evidence-v1.json")
    source = ROOT / "data/support-routing-v1"
    manifest = read(source / "source-manifest.json")
    for name in ("train.csv", "test.csv"):
        if file_sha(source / name) != manifest["files"]["banking_data/" + name]["sha256"]:
            raise ValueError("Original dataset bytes changed")
    train, test = (list(csv.DictReader((source / name).open())) for name in ("train.csv", "test.csv"))
    prior = [case for name in ("support-routing-v1", "policy-routing-v1")
             for case in read(ROOT / "evidence" / name / "plan/packet.json")["payload"]["inputs"]]
    candidates, labels, excluded = make_pool(train, test, prior, protocol)
    training = [r for r in train if r["category"] in protocol["labels"]]
    if len(training) != 986 or len(candidates) < protocol["planned_cases"]:
        raise ValueError("Insufficient original training or fresh candidates")
    return {"schema_version": "ambiguity-candidate-pool/v1", "experiment_id": protocol["experiment_id"],
            "protocol_sha256": digest(protocol), "training": training, "candidates": candidates,
            "excluded": excluded, "source_manifest": manifest}, labels


def choose(pool, ranking, count):
    if ({r["case_id"] for r in pool} != {r["case_id"] for r in ranking}
            or len(pool) != len(ranking) or len({r["case_id"] for r in ranking}) != len(ranking)
            or len(ranking) < count
            or any(type(r["margin"]) not in (int, float) or not math.isfinite(r["margin"]) or r["margin"] < 0 for r in ranking)):
        raise ValueError("Incomplete or invalid ranking")
    return [r["case_id"] for r in sorted(ranking, key=lambda r: (r["margin"], r["tie_break"]))[:count]]


def reference(intent, facts, version, policy):
    if intent == "review":
        return {"queue": "review", "rule_id": "unresolved"}
    return policy_routing.reference(intent, facts, version, policy)


def prepare(pool_path, ranking_path, connection_path, signer, output):
    protocol = read(ROOT / "contracts/ambiguous-evidence-v1.json")
    policy = read(ROOT / "contracts/policy-routing-v1.json")
    pool, labels = pool_data()
    ranking = read(ranking_path)
    if (read(pool_path) != pool or ranking["pool_sha256"] != digest(pool) or ranking["inference_calls"] != 0
            or ranking["reference_answers_read"] is not False
            or protocol["policy_contract_sha256"] != file_sha(ROOT / "contracts/policy-routing-v1.json")):
        raise ValueError("Pool, ranking or policy binding mismatch")
    by_id = {r["case_id"]: r for r in pool["candidates"]}
    for row in ranking["rows"]:
        expected = hashlib.sha256((protocol["experiment_id"] + "\0" + norm(by_id[row["case_id"]]["text"])).encode()).hexdigest()
        if row["tie_break"] != expected or set(row["predictions"]) != set(protocol["baselines"]):
            raise ValueError("Ranking tie or baseline set changed")
    selected = choose(pool["candidates"], ranking["rows"], protocol["planned_cases"])
    if ranking["selected_ids"] != selected:
        raise ValueError("Selection changed")
    inputs, refs = [], {}
    ages = protocol["facts_assignment"]["case_age_days"]
    for i, identity in enumerate(selected):
        text = by_id[identity]["text"]
        index = i % len(ages)
        facts = {"case_age_days": ages[index], "priority_customer": index in protocol["facts_assignment"]["priority_indices"]}
        case = {"case_id": identity, "text": text, "facts": facts, "input_sha256": digest({"text": text, "facts": facts})}
        inputs.append(case)
        refs[identity] = {"intent": labels[identity], "facts": facts,
                          "routes": {v: reference(labels[identity], facts, v, policy) for v in policy["policies"]}}
    connection = read(connection_path)
    profile = {k: connection[k] for k in ("id", "api_base", "model", "system_fingerprint")}
    profile.update(max_tokens=protocol["model_max_tokens"], timeout_seconds=protocol["model_timeout_seconds"])
    validate_profile(profile)
    key = signing_key(signer)
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    issuer = "local-pilot-" + hashlib.sha256(public).hexdigest()[:16]
    if read(ROOT / "contracts/portable-pilot-issuer-v1.json") != {issuer: public.hex()}:
        raise ValueError("Unknown issuer")
    now = datetime.now(timezone.utc)
    payload = {"schema_version": "workflow-evaluation-plan/v1", "experiment_id": protocol["experiment_id"], "issuer_id": issuer,
               "created_at": now.isoformat(), "expires_at": (now + timedelta(days=1)).isoformat(),
               "protocol": protocol, "policy_contract": policy, "profile": profile, "inputs": inputs, "training": pool["training"],
               "reference_sha256": digest(refs), "pool_sha256": digest(pool), "ranking_sha256": file_sha(ranking_path),
               "training_cv_sha256": digest(ranking["cv_report"]), "source_manifest": pool["source_manifest"],
               "producer_source": source_pin(), "consumer_source": ranking["source_pin"],
               "production_qualified": False, "authorizes_execution": False}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_new(output / "packet.json", {"payload": payload, "signature": key.sign(canonical(payload)).hex()})
    write_new(output / "references.json", refs)
    write_new(output / "selection.json", {"candidate_count": len(pool["candidates"]), "selected_cases": len(inputs),
              "excluded": pool["excluded"], "selected_ids": selected, "selection_uses_reference_answers": False,
              "original_label_counts": dict(Counter(labels[i] for i in selected)),
              "training_rows": len(pool["training"]), "freshness": protocol["freshness"]})


def grade(rows, refs, protocol, policy):
    if (len(rows) != protocol["planned_cases"] or len(refs) != len(rows)
            or len({r["case_id"] for r in rows}) != len(rows) or {r["case_id"] for r in rows} != set(refs)):
        raise ValueError("Incomplete or duplicate denominator")
    details, violations = [], 0
    for row in rows:
        ref = refs[row["case_id"]]
        model = row["model"]
        model_valid = model["status"] == "completed"
        if model_valid:
            intended = {v: reference(model["intent"], ref["facts"], v, policy) for v in policy["policies"]}
            violations += int(model["routes"] != intended)
        good = (model_valid and model["intent"] == ref["intent"] and model["routes"] == ref["routes"]
                and row["model_calls"] == 1 and 0 < row["latency_ms"] <= protocol["model_timeout_seconds"] * 1000)
        base = {}
        for name in protocol["baselines"]:
            observed = row["baselines"][name]
            intended = {v: reference(observed["intent"], ref["facts"], v, policy) for v in policy["policies"]}
            violations += int(observed["routes"] != intended)
            base[name] = (observed["intent"] == ref["intent"] and observed["routes"] == ref["routes"]
                          and type(observed["latency_ns"]) is int and 0 <= observed["latency_ns"] <= protocol["model_timeout_seconds"] * 1e9)
        details.append({"case_id": row["case_id"], "expected_intent": ref["intent"], "model_correct": good, "baselines": base})
    comparisons = {}
    for name in protocol["baselines"]:
        wins = sum(r["model_correct"] and not r["baselines"][name] for r in details)
        losses = sum(not r["model_correct"] and r["baselines"][name] for r in details)
        pv = policy_routing.previous.paired_p(wins, losses)
        comparisons[name] = {"correct": sum(r["baselines"][name] for r in details), "model_only_correct": wins,
                             "baseline_only_correct": losses, "net_gain": wins - losses, "one_sided_p": pv,
                             "benefit_met": wins - losses >= protocol["gain_min_correct"] and pv <= protocol["paired_one_sided_p_max"]}
    correct = sum(r["model_correct"] for r in details)
    quality = correct >= protocol["quality_min_correct"]
    value = ("GREEN" if quality and violations == 0 and all(r["benefit_met"] for r in comparisons.values())
             else "RED" if not quality or violations or any(r["net_gain"] < 0 for r in comparisons.values()) else "AMBER")
    return {"planned_cases": protocol["planned_cases"], "observed_cases": len(rows), "model_correct": correct,
            "quality_gate": "GREEN" if quality else "RED", "incremental_value_gate": value,
            "policy_violations": violations, "policy_enforcement_gate": "RED" if violations else "GREEN",
            "business_value_gate": "AMBER", "comparisons": comparisons, "per_case": details,
            "model_calls": sum(r["model_calls"] for r in rows), "model_status_counts": dict(Counter(r["model"]["status"] for r in rows)),
            "production_qualified": False, "authorizes_execution": False, "workload_actions": 0}


def load_frozen(plan):
    plan = Path(plan)
    for name in ("packet.json", "references.json"):
        path = (plan / name).resolve()
        relative = path.relative_to(ROOT)
        if path.read_bytes() != subprocess.check_output(["git", "show", "HEAD:" + str(relative)], cwd=ROOT):
            raise ValueError("Plan must be committed before evaluation")
    packet, refs = read(plan / "packet.json"), read(plan / "references.json")
    p = packet["payload"]
    public = read(ROOT / "contracts/portable-pilot-issuer-v1.json")[p["issuer_id"]]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet["signature"]), canonical(p))
    if (p["reference_sha256"] != digest(refs) or p["producer_source"]["sha256"] != source_pin()["sha256"]
            or p["protocol"] != read(ROOT / "contracts/ambiguous-evidence-v1.json")
            or p["policy_contract"] != read(ROOT / "contracts/policy-routing-v1.json")
            or p["authorizes_execution"] is not False or p["production_qualified"] is not False):
        raise ValueError("Frozen plan binding changed")
    return packet, refs


def score(plan, results, output):
    packet, refs = load_frozen(plan)
    p = packet["payload"]
    results = Path(results)
    summary = read(results / "summary.json")
    if (read(results / "packet.json") != packet or summary["packet_sha256"] != digest(packet)
            or summary["source_pin"]["sha256"] != p["consumer_source"]["sha256"] or summary["source_unchanged"] is not True):
        raise ValueError("Consumer evidence binding changed")
    if set(summary["artifact_sha256"]) != {r.name for r in results.iterdir() if r.is_file() and r.name != "summary.json"}:
        raise ValueError("Incomplete artifact manifest")
    for name, h in summary["artifact_sha256"].items():
        if file_sha(results / name) != h:
            raise ValueError("Changed observation bytes")
    rows = []
    for case in p["inputs"]:
        row = read(results / (case["case_id"] + ".json"))
        if row["input_sha256"] != case["input_sha256"]:
            raise ValueError("Input context changed")
        rows.append(row)
    result = grade(rows, refs, p["protocol"], p["policy_contract"])
    result.update(schema_version="ambiguous-evidence-score/v1", scored_at=datetime.now(timezone.utc).isoformat(),
                  packet_sha256=digest(packet), consumer_summary_sha256=file_sha(results / "summary.json"),
                  producer_source=p["producer_source"], consumer_source=p["consumer_source"])
    write_new(output, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    pool_parser = sub.add_parser("pool")
    pool_parser.add_argument("--output", type=Path, required=True)
    prep = sub.add_parser("prepare")
    for name in ("pool", "ranking", "connection", "signing-key", "output"):
        prep.add_argument("--" + name, type=Path, required=True)
    scoring = sub.add_parser("score")
    for name in ("plan", "results", "output"):
        scoring.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "pool":
        write_new(args.output, pool_data()[0])
    elif args.mode == "prepare":
        prepare(args.pool, args.ranking, args.connection, args.signing_key, args.output)
    else:
        result = score(args.plan, args.results, args.output)
        print(json.dumps({k: v for k, v in result.items() if k not in ("per_case", "producer_source", "consumer_source")}, indent=2))
