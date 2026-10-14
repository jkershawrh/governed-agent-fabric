"""Read-only cluster preflight. Never loads or prints Secret objects."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def collect(kubeconfig, context):
    prefix = ["oc", "--kubeconfig", kubeconfig, "--context", context, "--request-timeout=30s"]
    report = {"schema_version": "folsom.preflight/v1", "observed_at": datetime.now(timezone.utc).isoformat(),
              "checks": {}, "observations": {}, "read_only": True}
    queries = {"version": ["get", "clusterversion", "version", "-o", "json"],
               "nodes": ["get", "nodes", "-o", "json"],
               "operators": ["get", "csv", "-n", "redhat-ods-applications", "-o", "json"]}
    for name, args in queries.items():
        try:
            run = subprocess.run(prefix + args, capture_output=True, text=True, timeout=45)
        except (subprocess.TimeoutExpired, OSError):
            report["observations"][name] = {"state": "unavailable", "reason": "client_timeout_or_unavailable"}
            continue
        if run.returncode:
            reason = "credentials_rejected" if "provide credentials" in run.stderr or "must be logged in" in run.stderr.lower() else "query_unavailable"
            report["observations"][name] = {"state": "unavailable", "reason": reason}
            if reason == "credentials_rejected":
                break
            continue
        data = json.loads(run.stdout)
        if name == "version":
            report["observations"][name] = {"state": "observed", "version": data["status"]["desired"]["version"]}
            report["checks"].update(authenticated=True, version_observed=True)
        elif name == "nodes":
            nodes = []
            for item in data["items"]:
                ready = any(c["type"] == "Ready" and c["status"] == "True" for c in item["status"].get("conditions", []))
                capacity = item["status"].get("allocatable", {})
                nodes.append({"name": item["metadata"]["name"], "ready": ready,
                              "allocatable": {k: v for k, v in capacity.items() if k in ("cpu", "memory") or "gaudi" in k or "gpu" in k}})
            report["observations"][name] = {"state": "observed", "nodes": nodes}
            report["checks"]["ready_nodes_observed"] = bool(nodes) and all(n["ready"] for n in nodes)
        else:
            report["observations"][name] = {"state": "observed", "operators": [
                {"name": i["metadata"]["name"], "phase": i.get("status", {}).get("phase", "Unknown")}
                for i in data["items"]]}
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--kubeconfig", required=True)
    p.add_argument("--context", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = collect(a.kubeconfig, a.context)
    a.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"checks": report["checks"], "read_only": True}))
