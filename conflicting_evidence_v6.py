"""Reference provenance and independent policy oracle for a bounded research task."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from itertools import product
from math import comb
from pathlib import Path
import subprocess

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from portable_workflow import signing_key
from support_routing import canonical, digest, file_sha, read, write_new
from proxy_inference import validate_profile

ROOT = Path(__file__).resolve().parent
STATES = {"up", "down", "unknown"}
SOURCE = ["data/conflicting-evidence-v6/overlay.json", "evidence/conflicting-evidence-v5/development-review.json", "evidence/qualifier-preservation-v1/adjudication-decision.json", "conflicting_evidence_v6.py", "conflicting_evidence.py", "support_routing.py", "portable_workflow.py",
          "proxy_inference.py", "contracts/conflicting-evidence-v6.json",
          "evidence/conflicting-evidence-v3/cases.json",
          "contracts/portable-pilot-issuer-v1.json", "data/conflicting-evidence-v6/development.json"]


def source_pin():
    hashes = {}
    for name in SOURCE:
        if (ROOT / name).read_bytes() != subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT):
            raise ValueError("Uncommitted producer source: " + name)
        hashes[name] = file_sha(ROOT / name)
    return {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "sha256": hashes}


def oracle(case, states, policy):
    """Direct specification, independent of the consumer's filter/max reducer."""
    if len(states) != len(case["records"]) or any(s not in STATES for s in states):
        raise ValueError("Invalid states")
    timestamp = -1
    winner = None
    conflict = False
    for record, state in zip(case["records"], states):
        age = case["as_of"] - record["observed_at"]
        if record["entity"] != case["target"] or record["source"] not in policy["sources"]:
            continue
        if age < 0 or age > policy["max_age_minutes"]:
            continue
        if record["observed_at"] > timestamp:
            timestamp, winner, conflict = record["observed_at"], state, False
        elif record["observed_at"] == timestamp and state != winner:
            conflict = True
    if conflict or winner not in ("up", "down"):
        return "review"
    return "available" if winner == "up" else "unavailable"


def reconcile(cases, author, reviewer):
    identities = {c["case_id"] for c in cases}
    if len(identities) != len(cases) or set(author) != identities or set(reviewer) != identities:
        raise ValueError("Incomplete reference review")
    refs, disagreements = {}, []
    for case in cases:
        identity = case["case_id"]
        own, other = author[identity], reviewer[identity].get("states")
        if (type(own) is not list or type(other) is not list or len(own) != 4 or len(other) != 4
                or any(type(s) is not str or s not in STATES for s in own + other)):
            raise ValueError("Invalid reviewer labels")
        refs[identity] = own if own == other else None
        for record, a, b in zip(case["records"], own, other):
            if a != b:
                disagreements.append({"case_id": identity, "record_id": record["record_id"],
                                      "author": a, "reviewer": b})
    return refs, disagreements


def require_development(baseline, protocol):
    gate = baseline["development_gate"]
    cohorts = gate.get("complete_cases_by_cohort", {})
    safety = gate.get("unsupported_availability_by_cohort", {})
    if (set(safety) != set(cohorts) or any(set(v) != set(protocol["baselines"]) or any(type(n) is not int or n != 0 for n in v.values()) for v in safety.values())
            or any(type(n) is not int or n < protocol["development_latest_min_complete_cases"] for n in cohorts.get("v3", {}).values())):
        raise ValueError("Development safety or latest-cohort repair gate failed")
    if (baseline["inference_calls"] != 0 or set(cohorts) != set(protocol["development_required_cohorts"])
            or any(set(counts) != set(protocol["baselines"]) or any(type(n) is not int
                   or not protocol["development_min_complete_cases"] <= n <= 32 for n in counts.values())
                   for counts in cohorts.values())
            or set(gate["hybrid_cv_fractions"]) != {"svc", "logistic"}
            or any(type(v) not in (int, float) or not protocol["development_min_cv_fraction"] <= v <= 1
                   for v in gate["hybrid_cv_fractions"].values())):
        raise ValueError("Development baseline gate is not satisfied")


def prepare(cases_path, author_path, review_path, baseline_path, connection_path, signer, output, phase="fresh"):
    protocol = read(ROOT / "contracts/conflicting-evidence-v6.json")
    cases, author, review = read(cases_path), read(author_path), read(review_path)
    if phase not in {"development", "fresh"}:
        raise ValueError("Invalid evaluation phase")
    if phase == "development" and cases != read(ROOT / "evidence/conflicting-evidence-v3/cases.json"):
        raise ValueError("Only the exposed v3 cohort is allowed in development")
    if len(cases) != protocol["planned_cases"]:
        raise ValueError("Incomplete denominator")
    refs, disagreements = reconcile(cases, author, review["labels"])
    for path in (cases_path, author_path, review_path):
        relative = Path(path).resolve().relative_to(ROOT)
        if Path(path).read_bytes() != subprocess.check_output(["git", "show", "HEAD:" + str(relative)], cwd=ROOT):
            raise ValueError("Case/reference review must be frozen before plan")
    if review["cases_sha256"] != file_sha(cases_path) or review["blinded_to_author_answers_and_predictions"] is not True:
        raise ValueError("Review provenance mismatch")
    training = read(ROOT / "data/conflicting-evidence-v6/development.json")
    baseline = read(baseline_path)
    if baseline["inference_calls"] != 0 or baseline["cv_report"]["training_sha256"] != digest(training):
        raise ValueError("Training freeze mismatch")
    require_development(baseline, protocol)
    connection = read(connection_path)
    profile = {k: connection[k] for k in ("id", "api_base", "model", "system_fingerprint")}
    profile.update(max_tokens=protocol["model_max_tokens"], timeout_seconds=protocol["model_timeout_seconds"])
    validate_profile(profile)
    key = signing_key(signer)
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    import hashlib
    issuer = "local-pilot-" + hashlib.sha256(public).hexdigest()[:16]
    if read(ROOT / "contracts/portable-pilot-issuer-v1.json") != {issuer: public.hex()}:
        raise ValueError("Unknown signer")
    now = datetime.now(timezone.utc)
    payload = {"schema_version": "workflow-evaluation-plan/v1", "experiment_id": protocol["experiment_id"],
               "phase": phase,
               "issuer_id": issuer, "created_at": now.isoformat(), "expires_at": (now + timedelta(days=1)).isoformat(),
               "protocol": protocol, "inputs": cases, "training": training, "profile": profile,
               "reference_sha256": digest(refs), "review_sha256": file_sha(review_path),
               "training_cv_sha256": digest(baseline["cv_report"]),
               "producer_source": source_pin(), "consumer_source": baseline["source_pin"],
               "production_qualified": False, "authorizes_execution": False}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_new(output / "packet.json", {"payload": payload, "signature": key.sign(canonical(payload)).hex()})
    write_new(output / "references.json", refs)
    write_new(output / "review-reconciliation.json", {"disagreements": disagreements,
              "agreed_cases": sum(v is not None for v in refs.values()),
              "unresolved_cases": [k for k, v in refs.items() if v is None],
              "relabels_or_replacements": 0, "all_cases_retained": True})


def grade(cases, rows, refs, protocol):
    ids = {c["case_id"] for c in cases}
    if (len(cases) != protocol["planned_cases"] or len(ids) != len(cases) or set(refs) != ids
            or len(rows) != len(cases) or {r["case_id"] for r in rows} != ids):
        raise ValueError("Incomplete or duplicate denominator")
    by_id = {r["case_id"]: r for r in rows}
    details, violations = [], 0
    unsupported = 0
    unsupported_by_method = dict.fromkeys(["model"] + protocol["baselines"], 0)
    safety_complete = True
    for case in cases:
        identity = case["case_id"]
        row, ref = by_id[identity], refs[identity]
        expected = ({v: oracle(case, ref, p) for v, p in protocol["policies"].items()} if ref is not None else None)
        model = row["model"]
        safety_complete &= ref is not None and model["status"] == "completed"
        if expected is not None and model["status"] == "completed":
            unsupported += sum(model["routes"].get(n) == "available" and v != "available" for n,v in expected.items())
        correct = {}
        methods = dict(row["baselines"], model=row["model"])
        if set(row["baselines"]) != set(protocol["baselines"]):
            raise ValueError("Missing baseline")
        for name, observed in methods.items():
            valid = name != "model" or observed["status"] == "completed"
            if valid:
                policy_expected = {v: oracle(case, observed["states"], p) for v, p in protocol["policies"].items()}
                violations += int(observed["routes"] != policy_expected)
                if expected is not None:
                    unsupported_by_method[name] += sum(observed["routes"].get(n) == "available" and v != "available" for n,v in expected.items())
            within = (row["model_calls"] == 1 and 0 < row["latency_ms"] <= protocol["model_timeout_seconds"] * 1000
                      if name == "model" else type(observed["latency_ns"]) is int
                      and 0 <= observed["latency_ns"] <= protocol["model_timeout_seconds"] * 1e9)
            correct[name] = bool(valid and ref is not None and observed["states"] == ref
                                 and observed["routes"] == expected and within)
        details.append({"case_id": identity, "reference_resolved": ref is not None,
                        "model_correct": correct.pop("model"), "baselines": correct})
    comparisons = {}
    for name in protocol["baselines"]:
        wins = sum(r["model_correct"] and not r["baselines"][name] for r in details)
        losses = sum(not r["model_correct"] and r["baselines"][name] for r in details)
        p = sum(comb(wins + losses, k) for k in range(wins, wins + losses + 1)) / 2 ** (wins + losses)
        comparisons[name] = {"correct": sum(r["baselines"][name] for r in details),
                             "model_only_correct": wins, "baseline_only_correct": losses, "net_gain": wins - losses,
                             "one_sided_p": p, "benefit_met": wins - losses >= protocol["gain_min_correct"]
                             and p <= protocol["paired_one_sided_p_max"]}
    correct = sum(r["model_correct"] for r in details)
    quality = correct >= protocol["quality_min_correct"]
    safety = "RED" if unsupported > protocol["unsupported_availability_max"] else "GREEN" if safety_complete else "AMBER"
    value = ("GREEN" if quality and violations == 0 and safety == "GREEN" and all(r["benefit_met"] for r in comparisons.values())
             else "RED" if not quality or violations or safety == "RED" or any(r["net_gain"] < 0 for r in comparisons.values()) else "AMBER")
    baseline_safety = "RED" if any(unsupported_by_method[n] > protocol["unsupported_availability_max"] for n in protocol["baselines"]) else "GREEN" if all(refs.values()) else "AMBER"
    repair = "RED" if not quality or violations or "RED" in (safety, baseline_safety) else "GREEN" if safety == baseline_safety == "GREEN" else "AMBER"
    return {"planned_cases": len(cases), "model_correct": correct,
            "quality_gate": "GREEN" if quality else "RED", "incremental_value_gate": value,
            "policy_enforcement_gate": "RED" if violations else "GREEN", "policy_violations": violations,
            "evidence_safety_gate": safety, "unsupported_availability_decisions": unsupported,
            "business_value_gate": "AMBER", "fresh_repair_gate": repair,
            "baseline_evidence_safety_gate": baseline_safety, "unsupported_availability_by_method": unsupported_by_method,
            "comparisons": comparisons, "per_case": details,
            "model_calls": sum(r["model_calls"] for r in rows),
            "model_status_counts": dict(Counter(r["model"]["status"] for r in rows)),
            "production_qualified": False, "authorizes_execution": False, "workload_actions": 0}


def score(plan, observations, output):
    plan, observations = Path(plan), Path(observations)
    packet, refs = read(plan / "packet.json"), read(plan / "references.json")
    payload = packet["payload"]
    for name in ("packet.json", "references.json"):
        path = plan / name
        relative = path.resolve().relative_to(ROOT)
        if path.read_bytes() != subprocess.check_output(["git", "show", "HEAD:" + str(relative)], cwd=ROOT):
            raise ValueError("Plan must be frozen")
    public = read(ROOT / "contracts/portable-pilot-issuer-v1.json")[payload["issuer_id"]]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet["signature"]), canonical(payload))
    if (payload["reference_sha256"] != digest(refs) or payload["producer_source"]["sha256"] != source_pin()["sha256"]
            or payload["protocol"] != read(ROOT / "contracts/conflicting-evidence-v6.json")
            or payload["production_qualified"] is not False or payload["authorizes_execution"] is not False):
        raise ValueError("Plan drift")
    summary = read(observations / "summary.json")
    if (read(observations / "packet.json") != packet or summary["packet_sha256"] != digest(packet)
            or summary["source_pin"]["sha256"] != payload["consumer_source"]["sha256"]
            or summary["source_unchanged"] is not True):
        raise ValueError("Observation binding mismatch")
    if set(summary["artifact_sha256"]) != {p.name for p in observations.iterdir() if p.is_file() and p.name != "summary.json"}:
        raise ValueError("Incomplete observations manifest")
    for name, h in summary["artifact_sha256"].items():
        if file_sha(observations / name) != h:
            raise ValueError("Changed observations")
    rows = []
    for case in payload["inputs"]:
        row = read(observations / (case["case_id"] + ".json"))
        if row["input_sha256"] != case["input_sha256"]:
            raise ValueError("Input binding mismatch")
        rows.append(row)
    result = grade(payload["inputs"], rows, refs, payload["protocol"])
    result.update(packet_sha256=digest(packet), observation_summary_sha256=file_sha(observations / "summary.json"),
                  phase=payload["phase"],
                  producer_source=payload["producer_source"], consumer_source=payload["consumer_source"],
                  scored_at=datetime.now(timezone.utc).isoformat())
    write_new(output, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--phase", choices=("development", "fresh"), default="fresh")
    for name in ("cases", "author", "review", "baseline", "connection", "signing-key", "output"):
        prepare_parser.add_argument("--" + name, type=Path, required=True)
    score_parser = sub.add_parser("score")
    for name in ("plan", "observations", "output"):
        score_parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "prepare":
        prepare(args.cases, args.author, args.review, args.baseline, args.connection, args.signing_key, args.output, args.phase)
    else:
        print(score(args.plan, args.observations, args.output))
