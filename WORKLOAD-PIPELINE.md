# Workload qualification pipeline

This guide describes the current local runner. See [current status](docs/status.md) for completed experiments and the next qualification gate. The runner is not a production scheduler and grants no execution authority.

## Run from this repository

After installing `requirements.txt` in the environment described in the [README](README.md):

```sh
mkdir -p runs
.venv/bin/python workload_pipeline.py freeze --manifest contracts/workload-suite.json --output runs/example-frozen.json
.venv/bin/python workload_pipeline.py run --bundle runs/example-frozen.json --output-dir runs/example
```

Choose new paths: frozen bundles and run directories are create-only. A run saves `report.json`, `trials.jsonl`, `frozen-bundle.json` and `feedback-quarantine.json`. Exit codes are 0 for GREEN, 2 for RED and 3 for AMBER. The seed suite intentionally returns RED because historical model-quality failures remain failures. This offline example makes no new model calls.

The seed manifest contains five workload definitions across access triage, quota/admission interpretation and network-boundary interpretation. It executes deterministic controls and replays retained model responses from exposed snapshots. Repetition does not establish fresh quality or model reliability.

Local workers have hard subprocess deadlines. Errors, timeouts and unrun decisions remain visible. Evaluation and report aggregation run in the parent process; this is not a container sandbox or cluster resource limiter. Frozen bundles bind their local source; source changes require a new freeze.

## Adapter boundaries

- `typed-triage` handles the operational snapshot contract. `replay` checks retained responses and their original bindings without inference.
- Local model and optional `litellm-proxy` adapters support bounded inference experiments. Provider address, model and configuration belong in candidate profiles; remote access requires explicit enablement and runtime-only credentials. The [proxy protocol](docs/proxy-benchmark-protocol-v1.md) records that experiment's configuration boundary.
- `maas-live` supports the historical scoped Granite pilot with injected identity, gateway CA and service address. Its parent owns short-lived keys and checks cleanup. `rhoai-learning` and its shared services remain excluded.
- Task-specific classification and clause procedures add their own schemas, evidence checks and verifiers. The [documentation index](docs/index.md) links their versioned protocols. The current fresh-clause stage uses its dedicated freeze/run/audit interface described in the [stage-runner document](docs/fresh-clause-runner-v2.md).

Historical deployment manifests contain source-bound bundles for their original revisions. Do not reuse one as a current deployment. No dedicated OpenShift AI Data Science Pipelines service, generic model deployment or fleet management is implemented here. HTTP timeouts do not prove provider-side cancellation.

## Add a workload

Define its task and rubric, output schema, procedure revision, evidence requirements, allowed scope, budgets and credible baseline. Then add explicit workload, candidate and case lists. Lists prevent an accidental all-models-by-all-workloads expansion.

A new task requires a suitable adapter and verifier. Generic JSON validity cannot establish correctness. Add reviewed built-in behavior and boundary checks; arbitrary shell/plugin code in manifests is rejected. Use [contribution rules](CONTRIBUTING.md) to retain actual test-first and evaluation evidence. Freeze again after source changes.

Exact-output grades bind candidate, profile, procedure, input, output and provenance. Missing, duplicated or incompatible grades remain AMBER; demonstrated required failures remain RED. Imported grades and declared data origins are trusted inputs, not authenticated receipts. Declared held-out status does not independently establish non-contamination; source separation and access history need their own evidence.

## Qualification and feedback

The [qualification standards](contracts/qualification-standards.json) require scope-specific quality, authority-boundary behavior, load/resource measurements, recovery, provenance and business value. Record input/output sizes, concurrency and the actual environment. Do not extrapolate one serial point to fleet capacity. When profiles differ in several factors, report a configuration comparison rather than a causal model-weight effect.

Failure records go to quarantine for independent review. No training export, training job or automatic memory promotion exists. Evaluation data must remain separate from future tuning. A passing local screen cannot grant operational eligibility, prove learning transfer or authorize actions.
