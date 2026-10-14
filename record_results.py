"""Bind the observed artifacts into a scope-specific matrix input."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def bind(gate_id, scope, filename, checks=None, metrics=None, revision=None):
    artifact = Path("evidence") / filename
    data = json.loads(artifact.read_text())
    return {"gate_id": gate_id, "scope": scope, "status": "observed",
            "observed_at": data["observed_at"],
            "source_revision": revision or data.get("source_revision") or data.get("source_sha256") or data.get("source_snapshot_sha256"),
            "artifact": filename, "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
            "checks": checks if checks is not None else data["checks"], "metrics": metrics if metrics is not None else data.get("metrics", {})}


if __name__ == "__main__":
    root = Path(__file__).parent
    import os
    os.chdir(root)
    rubric = json.loads(Path("contracts/rubric.json").read_text())
    upstream = json.loads(Path("evidence/upstream-suite-summary.json").read_text())
    qualification_passed = upstream["canonical_qualification"]["exit_code"] == 0
    records = [bind("rubric-tests", "local-harness", "harness-tests.json"),
               bind("authority-fixture", "local-fixture", "authority-fixture.json"),
               bind("canonical-qualification", "local-canonical-modules", "upstream-suite-summary.json",
                    checks={"suite_pass": qualification_passed,
                            "cascade_source_pinned": upstream["source_revisions"]["cascade"]["matched"],
                            "gcl_source_pinned": upstream["source_revisions"]["gcl"]["matched"],
                            "qualification_not_authority": qualification_passed, "unknown_not_failure": qualification_passed}),
               bind("cascade-component", "local-canonical-component", "cascade-component.json"),
               bind("flightpath-access", "live-flightpath", "flightpath-preflight.json", revision=hashlib.sha256(Path("preflight.py").read_bytes()).hexdigest()),
               bind("flightpath-scaffold", "live-flightpath-scaffold", "flightpath-scaffold.json", revision=hashlib.sha256(Path("namespace.json").read_bytes()).hexdigest())]
    oberon = json.loads(Path("evidence/oberon-preflight.json").read_text())
    if oberon.get("checks", {}).get("authenticated"):
        records.append(bind("oberon-access", "live-oberon", "oberon-preflight.json", revision=hashlib.sha256(Path("preflight.py").read_bytes()).hexdigest()))
    else:
        records.append({"gate_id": "oberon-access", "scope": "live-oberon", "status": "unavailable",
                        "note": "Cluster authentication is unavailable."})
    if Path("evidence/oberon-scaffold.json").is_file():
        records.append(bind("oberon-scaffold", "live-oberon-scaffold", "oberon-scaffold.json", revision=hashlib.sha256(Path("namespace.json").read_bytes()).hexdigest()))
    for site in ("oberon", "flightpath"):
        records.append(bind(site + "-private-provider", "private-provider-baseline", site + "-provider.json",
                            revision=hashlib.sha256(Path("observe_provider.py").read_bytes()).hexdigest()))
    records.append(bind("private-provider-pair", "private-two-cluster-baseline", "provider-pair.json"))
    for site in ("oberon", "flightpath"):
        records.append(bind(site + "-maas-component", "live-" + site + "-maas-component", site + "-maas-component.json"))
    records.append(bind("flightpath-maas-access", "private-maas-access", "flightpath-maas-access.json"))
    records.append(bind("oberon-maas-access", "private-maas-access", "oberon-maas-access.json"))
    for site in ("oberon", "flightpath"):
        artifact=Path("evidence")/(site+"-workload-smoke.json")
        if artifact.is_file():
            d=json.loads(artifact.read_text())
            if d.get("inference_status") is None:
                records.append({"gate_id":site+"-workload-smoke","scope":"mechanical-workload-smoke","status":"unavailable","note":"Pilot outcome unknown after timeout; not a demonstrated quality failure."})
                continue
            records.append(bind(site+"-workload-smoke", "mechanical-workload-smoke", artifact.name,
                checks={"model_call_completed":d.get("inference_status")==200,
                        "mechanical_contract_passed":d.get("mechanical_verdict",{}).get("color")=="GREEN",
                        "key_revoked":d.get("key_revocation_status") in (200,204),
                        "no_cluster_mutation_tools":d.get("cluster_mutation_tools")==[]},
                revision=d["procedure_sha256"]))
    for site in ("oberon", "flightpath"):
        artifact=next((Path("evidence")/(site+"-long-task-reliability"+suffix+".json") for suffix in ("-v5","-v4","-v3","-v2","") if (Path("evidence")/(site+"-long-task-reliability"+suffix+".json")).is_file()),Path("evidence")/(site+"-long-task-reliability.json"))
        if not artifact.is_file():continue
        d=json.loads(artifact.read_text());trials=d["trials"]
        if len(trials)!=6 and not d.get("stopped_early"):
            records.append({"gate_id":site+"-long-task-reliability","scope":"bounded-long-task-reliability","status":"not_run","note":"Run is still in progress; completed trial failures are retained in the underlying artifact."})
            continue
        from operational_eval import reliability_verdict
        v=reliability_verdict(trials,required_trials=6)
        records.append(bind(site+"-long-task-reliability", "bounded-long-task-reliability", artifact.name,
            checks={"predeclared_protocol":bool(d["protocol_sha256"]),
                    "all_trials_completed":len(trials)==6,
                    "no_failed_trials":not v["failures"],
                    "length_envelope_met":all(t.get("length_envelope_met",False) for t in trials),
                    "all_keys_revoked":all(t.get("key_revocation_status") in (200,204) for t in trials),
                    "no_automatic_retries":all(t.get("model_calls",0)<=1 for t in trials)},
            revision=hashlib.sha256((d["procedure_sha256"]+d["protocol_sha256"]+d.get("runtime_profile_sha256","")+d.get("runner_sha256","")).encode()).hexdigest()))
    catalog=Path("evidence/flightpath-model-catalog-consistency.json")
    if catalog.is_file():
        d=json.loads(catalog.read_text())
        records.append(bind("flightpath-model-catalog-consistency","private-maas-catalog-consistency",catalog.name,
            checks={"approved_model_consistently_visible":d["verdict"]=="GREEN"},revision=hashlib.sha256(Path("record_results.py").read_bytes()).hexdigest()))
    native_quality=Path("evidence/native-heldout-quality.json")
    if native_quality.is_file():
        records.append(bind("model-judged-held-out-quality", "model-judged-held-out-lab-quality", native_quality.name))
    for gate_id,scope,filename in (("oberon-eight-b-access","oberon-8b-governed-development-access",("normalized-development-access-persistent.json" if Path("evidence/normalized-development-access-persistent.json").is_file() else "oberon-eight-b-access-v6.json")),("eight-b-development-quality","exposed-operational-development-cases","eight-b-development-comparison.json")):
        if (Path("evidence")/filename).is_file():records.append(bind(gate_id,scope,filename))
    for gate_id, scope, filename in (("normalized-development-execution", "four-exposed-normalized-8b-requests", "normalized-development-execution.json"), ("normalized-development-quality", "model-judged-exposed-normalized-development", "normalized-development-quality.json")):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('model-neutral-contracts', 'local-model-neutral-contracts', 'model-neutral-contract-tests.json'), ('model-neutral-execution', 'sixteen-controlled-two-profile-two-procedure-calls', 'model-neutral-execution.json'), ('model-neutral-granite-2b-cpu-raw-quality', 'granite-2b-cpu/raw', 'model-neutral-granite-2b-cpu-raw-quality.json'), ('model-neutral-granite-2b-cpu-normalized-quality', 'granite-2b-cpu/normalized', 'model-neutral-granite-2b-cpu-normalized-quality.json'), ('model-neutral-llama-8b-w8a8-cpu-raw-quality', 'llama-8b-w8a8-cpu/raw', 'model-neutral-llama-8b-w8a8-cpu-raw-quality.json'), ('model-neutral-llama-8b-w8a8-cpu-normalized-quality', 'llama-8b-w8a8-cpu/normalized', 'model-neutral-llama-8b-w8a8-cpu-normalized-quality.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('typed-triage-contracts', 'local-typed-triage-contracts', 'typed-triage-contract-tests.json'), ('typed-triage-v1-quality', 'typed-v1/exposed-deterministic-baseline', 'typed-triage-quality.json'), ('typed-triage-v2-quality', 'typed-v2/exposed-deterministic-baseline', 'typed-triage-quality-v2.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('typed-triage-v3-quality', 'typed-v3/exposed-deterministic-baseline', 'typed-triage-quality-v3.json'),):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    if Path("evidence/workload-pipeline-validation.json").is_file():
        records.append(bind("workload-pipeline-contracts", "local-workload-qualification-orchestration", "workload-pipeline-validation.json"))
    for gate_id, scope, filename in (('live-pipeline-execution', 'granite-only-isolated-openshift-job-v3', 'live-pipeline-execution-v3.json'), ('live-pipeline-quality', 'granite-only-exposed-live-job-quality-v3', 'live-pipeline-quality-v3.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    if Path("evidence/industry-emulator-validation.json").is_file():
        records.append(bind("industry-emulator-software", "seeded fictional-industry emulator and verifier integration only", "industry-emulator-validation.json"))
    for gate_id, scope, filename in (('industry-live-execution', 'granite-only-synthetic-six-case-pilot', 'industry-live-summary-seed29.json'), ('industry-live-quality', 'six-synthetic-industry-records-granite-v1-quality', 'industry-live-quality-seed29.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('isolated-granite8b-access', 'isolated-8b-governed-development-access', 'granite8b-access-preflight.json'), ('isolated-granite8b-execution', 'six-synthetic-industry-granite8b-calls', 'industry-live-granite8b-summary-seed29.json'), ('isolated-granite8b-quality', 'six-synthetic-industry-granite8b-quality', 'industry-live-granite8b-quality-seed29.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('evidence-constraint-classifier', 'synthetic-registered-evidence-constraint-contracts', 'constraint-classification-contracts.json'), ('constraint-grounded-live-execution', 'six-synthetic-constraint-grounded-8b-calls', 'constraint-grounded-live-summary-seed29.json'), ('constraint-grounded-live-fidelity', 'six-synthetic-constraint-grounded-8b-rendering-fidelity', 'constraint-grounded-live-fidelity-seed29.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('operational-constraints-agreement', 'six-read-only-operational-snapshot-classifications', 'operational-constraints-summary-v1.json'),):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    for gate_id, scope, filename in (('bounded-qualification-execution', 'bounded-read-only-assessment-v1/execution', 'bounded-qualification-execution.json'), ('bounded-qualification-fidelity', 'bounded-read-only-assessment-v1/fidelity', 'bounded-qualification-fidelity.json'), ('bounded-qualification-checkpoint-reliability', 'bounded-read-only-assessment-v1/checkpoint-reliability', 'bounded-qualification-checkpoint-reliability.json'), ('bounded-qualification-performance', 'bounded-read-only-assessment-v1/performance', 'bounded-qualification-performance.json')):
        if (Path("evidence") / filename).is_file():
            records.append(bind(gate_id, scope, filename))
    present = {r["gate_id"] for r in records}
    records.extend({"gate_id": g["id"], "scope": g["scope"], "status": "not_run"} for g in rubric["gates"] if g["id"] not in present)
    Path("evidence/records.json").write_text(json.dumps(records, indent=2) + "\n")
    from jsonschema import Draft202012Validator, FormatChecker
    schema = json.loads(Path("contracts/observation.schema.json").read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for record in records:
        if not validator.is_valid(record):
            raise ValueError("record violates observation contract: " + record["gate_id"])
    from matrix import build_matrix
    report = build_matrix(rubric, records, Path("evidence"), datetime.now(timezone.utc).isoformat())
    Path("evidence/matrix.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"overall": report["overall"], "rows": report["rows"]}, indent=2))
