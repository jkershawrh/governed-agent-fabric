"""Collect safe, testbed-only provider evidence; never fetch Secret objects."""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def provider_identity_checks(pods, expected_image):
    servers = [c for p in pods for c in p.get("images", []) if c.get("name") == "model-server"]
    return {"provider_ready": bool(servers) and all(c.get("ready") is True for c in servers),
            "runtime_digest_matched": bool(servers) and all(c.get("image_id") == expected_image for c in servers)}


def pair_checks(a, b):
    return {"both_observed": a.get("state") == b.get("state") == "observed",
            "same_model_artifact": bool(a.get("model_manifest", {}).get("artifact_sha256")) and a.get("model_manifest") == b.get("model_manifest"),
            "both_ready": all(x.get("checks", {}).get("provider_ready") is True for x in (a, b)),
            "runtime_pins_matched": all(x.get("checks", {}).get("runtime_digest_matched") is True for x in (a, b)),
            "both_artifacts_bound": all(x.get("checks", {}).get("artifact_manifest_bound") is True for x in (a, b))}


def observe(config, context):
    prefix = ["oc", "--kubeconfig", config, "--context", context, "--request-timeout=20s"]
    pods = subprocess.run(prefix + ["get", "pods", "-n", "folsom-agent-testbed", "-l", "role=granite-provider", "-o", "json"],
                          capture_output=True, text=True, timeout=30)
    report = {"observed_at": datetime.now(timezone.utc).isoformat(), "scope": "private-provider-baseline", "checks": {}}
    if pods.returncode:
        report["state"] = "unavailable"
        return report
    data = json.loads(pods.stdout)
    report["pods"] = []
    for p in data["items"]:
        states = p.get("status", {}).get("containerStatuses", [])
        report["pods"].append({"name": p["metadata"]["name"], "node": p["spec"].get("nodeName"),
                              "images": [{"name": c["name"], "image_id": c.get("imageID"), "ready": c.get("ready", False)} for c in states]})
    logs = subprocess.run(prefix + ["logs", "job/provider-qualification", "-n", "folsom-agent-testbed"], capture_output=True, text=True, timeout=30)
    lines = [l[len("QUALIFICATION_REPORT "):] for l in logs.stdout.splitlines() if l.startswith("QUALIFICATION_REPORT ")]
    if not lines:
        report["state"] = "not_observed"
        return report
    q = json.loads(lines[-1])
    manifest = q["model_manifest"]
    expected = manifest["artifact_sha256"]
    body = {k: v for k, v in manifest.items() if k != "artifact_sha256"}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    report.update(q)
    report["state"] = "observed"
    from model_manifest import IMAGE
    report["checks"].update(provider_identity_checks(report["pods"], IMAGE))
    report["checks"]["artifact_manifest_bound"] = digest == expected
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--kubeconfig", required=True)
    p.add_argument("--context", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = observe(a.kubeconfig, a.context)
    a.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"state": report["state"], "checks": report["checks"]}))
