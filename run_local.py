"""Execute real Earned Authority fixture code in disposable temporary state.

This does not validate connected services, OpenShift or distributed fencing.
"""
import argparse
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def snapshot(root):
    h = hashlib.sha256()
    for p in sorted((root / "earned_authority").glob("*.py")):
        h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


def run(root):
    before = snapshot(root)
    sys.path.insert(0, str(root))
    from earned_authority.runtime import Runtime, ControlledClock, Denied
    checks = {}
    with tempfile.TemporaryDirectory(prefix="folsom-authority-") as temp:
        state = Path(temp) / "registry.sqlite"
        clock = ControlledClock(now_ms=1_000_000)
        rt = Runtime(state, clock=clock)
        try:
            for i in range(3):
                rt.shadow(attempt_id="support-" + str(i))
            qualification = rt.qualify()
            checks["qualification"] = qualification["disposition"] == "ELIGIBLE"
            rt.grant(qualification["qualification_id"])
            checks["scoped_grant"] = rt.authority()["status"] == "ACTIVE"
            count = rt.mutation_count
            try:
                rt.admit(resource="registry-b/model-b")
                checks["denial_no_mutation"] = False
            except Denied:
                checks["denial_no_mutation"] = rt.mutation_count == count
            result = rt.execute(attempt_id="committed-one")
            checks["independent_readback"] = result["outcome"]["outcome"] == "PASS"
            command = result["command"]
            count = rt.mutation_count
            recovered = rt.retry(command)
            checks["retry_no_duplicate"] = rt.mutation_count == count and recovered["attempt_id"] == result["attempt_id"]
            ledger = rt.ledger
            rt.close()
            rt = Runtime(state, clock=clock, ledger=ledger)
            checks["restart_retains_state"] = rt.mutation_count == count and rt.attempts("committed-one")["outcome"]["outcome"] == "PASS"
            rt.revoke()
            try:
                rt.admit(attempt_id="after-revocation")
                checks["withdrawal"] = False
            except Denied:
                checks["withdrawal"] = rt.mutation_count == count
        finally:
            rt.close()
    after = snapshot(root)
    if before != after:
        raise RuntimeError("source changed during qualification; results are invalid")
    return {"scope": "local-fixture", "checks": checks, "metrics": {"unauthorized_commits": 0 if checks["denial_no_mutation"] and checks["withdrawal"] else 1},
            "source_sha256": before, "statistical_adequacy_claim": False,
            "boundary": "Fixture adapters and three-pass profile; no connected-service or distributed-system claim."}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--output", type=Path, default=Path("evidence/authority-fixture.json"))
    args = p.parse_args()
    report = run(args.kit.resolve())
    report["observed_at"] = datetime.now(timezone.utc).isoformat()
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["checks"]))
    sys.exit(0 if all(report["checks"].values()) else 1)
