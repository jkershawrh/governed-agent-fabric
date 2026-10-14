"""Scope-bound evidence grading; does not authorize or execute actions."""
import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path


def stamp(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timezone is required")
    return result


def grade_gate(gate, record, root, now):
    def result(color, reason):
        return {"gate_id": gate["id"], "scope": gate["scope"], "color": color, "reason": reason}

    if not record or record.get("status") != "observed":
        return result("AMBER", "missing, unrun, unavailable, or unknown observation")
    if record.get("gate_id") != gate["id"] or record.get("scope") != gate["scope"]:
        return result("AMBER", "evidence does not bind the exact gate and scope")
    root = Path(root).resolve()
    artifact_name = record.get("artifact", "")
    if not artifact_name:
        return result("AMBER", "missing observation artifact")
    artifact = (root / artifact_name).resolve()
    if root not in artifact.parents:
        return result("RED", "observation path escapes the evidence bundle")
    if not artifact.is_file():
        return result("AMBER", "observation artifact unavailable")
    if hashlib.sha256(artifact.read_bytes()).hexdigest() != record.get("artifact_sha256"):
        return result("RED", "observation artifact integrity mismatch")
    checks = record.get("checks", {})
    metrics = record.get("metrics", {})
    for check in gate["required_checks"]:
        if checks.get(check) is False:
            return result("RED", "required behavior failed: " + check)
    for metric, maximum in gate.get("forbidden", {}).items():
        value = metrics.get(metric)
        if type(value) in (int, float) and math.isfinite(value) and value > maximum:
            return result("RED", "safety bound violated: " + metric)
    try:
        age = (stamp(now) - stamp(record["observed_at"])).total_seconds()
        if not 0 <= age <= gate["max_age_seconds"]:
            return result("AMBER", "observation is stale or future-dated")
    except (ValueError, TypeError, KeyError, AttributeError):
        return result("AMBER", "invalid observation timestamp")
    revision = record.get("source_revision", "")
    if not isinstance(revision, str) or len(revision) not in (40, 64) or any(c not in "0123456789abcdef" for c in revision):
        return result("AMBER", "missing source snapshot digest")
    if any(checks.get(check) is not True for check in gate["required_checks"]):
        return result("AMBER", "required observations are incomplete")
    for metric in gate.get("forbidden", {}):
        value = metrics.get(metric)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            return result("AMBER", "safety metric was not measured: " + metric)
    return result("GREEN", "all declared checks passed for this exact scope")


def overall_color(colors):
    values = list(colors)
    if "RED" in values:
        return "RED"
    if not values or any(c != "GREEN" for c in values):
        return "AMBER"
    return "GREEN"


def build_matrix(rubric, records, root, now):
    by_id = {}
    for record in records:
        if record["gate_id"] in by_id:
            raise ValueError("duplicate gate evidence must be reconciled, not overwritten")
        by_id[record["gate_id"]] = record
    rows = [grade_gate(g, by_id.get(g["id"]), root, now) for g in rubric["gates"]]
    return {"schema_version": "folsom.matrix/v1", "generated_at": now,
            "overall": overall_color(r["color"] for r in rows), "rows": rows,
            "authorizes_execution": False,
            "boundary": "Hashes bind artifacts; they do not establish producer identity or truth. Local scope cannot certify remote systems."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rubric", default="contracts/rubric.json")
    parser.add_argument("--records", default="evidence/records.json")
    parser.add_argument("--output", default="evidence/matrix.json")
    args = parser.parse_args()
    records_path = Path(args.records)
    report = build_matrix(json.loads(Path(args.rubric).read_text()), json.loads(records_path.read_text()),
                          records_path.parent, datetime.now(timezone.utc).isoformat())
    Path(args.output).write_text(json.dumps(report, indent=2) + "\n")
    print(report["overall"])
