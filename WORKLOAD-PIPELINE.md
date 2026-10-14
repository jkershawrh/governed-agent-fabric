# Workload qualification pipeline

This runnable local pipeline freezes workload definitions, runs bounded local adapters or replays retained inference outputs, checks output schemas, binds imported independent grades to the exact output/input/procedure/profile, and emits a scoped red/amber/green matrix. It grants no execution authority. It is not yet deployed in OpenShift AI Data Science Pipelines and now has an explicitly enabled Granite-only MaaS pilot adapter.

The included suite has three task families: model-access triage, quota/admission interpretation and network-boundary interpretation. Raw and normalized model-triage comparison arms bring the total to five workload definitions and seven configuration cells. The first run performs eight new deterministic executions of four exposed historical snapshots, and replays sixteen previously observed model calls. No new inference or fresh holdout is claimed. Replaying an output repeatedly cannot prove model reliability.

## Run it

From this workspace root, use its existing Python environment:

```sh
PYTHONPATH=work/testbed/delivery-deps work/testbed/venv/bin/python outputs/folsom-agent-testbed/workload_pipeline.py freeze --manifest outputs/folsom-agent-testbed/contracts/workload-suite.json --output outputs/folsom-agent-testbed/evidence/my-suite-frozen.json
PYTHONPATH=work/testbed/delivery-deps work/testbed/venv/bin/python outputs/folsom-agent-testbed/workload_pipeline.py run --bundle outputs/folsom-agent-testbed/evidence/my-suite-frozen.json --output-dir outputs/folsom-agent-testbed/evidence/my-suite-run
```

Use new paths each time. Both frozen bundles and run directories are create-only. The run saves `report.json`, `trials.jsonl`, `frozen-bundle.json` and `feedback-quarantine.json`. Its process exit code is 0 for GREEN, 2 for RED and 3 for AMBER; the seed suite intentionally returns RED because the retained model-quality failures remain failures. Local workers have hard subprocess timeouts; every timeout or adapter error is retained, and no retry silently repairs it. Evaluation and report aggregation run in the parent process; this is not a container sandbox or cluster resource limiter.

To use another Python environment, install `requirements.txt` and run the same module with that environment. Bundles bind the local adapter source hashes; source changes require a new freeze. Imported grades and declared data origins remain trusted inputs, not authenticated receipts.

## Add workloads

Copy a workload entry in `contracts/workload-suite.json` and assign a unique workload ID, procedure revision, JSON output schema, trial/deadline budget, candidate profile and sanitized cases. Workload and candidate lists are explicit, avoiding an accidental all-models-by-all-workloads inference bill.

`maas-live` now supports the approved Granite endpoint in `folsom-agent-testbed`. It requires explicit enablement and injected projected identity, gateway CA and service address; credentials are never frozen into the workload plan. The parent owns short-lived keys and revokes them after worker completion or timeout, with readback and fail-stop on uncertain cleanup. `rhoai-learning`, its shared pipeline service and its 8B endpoint are excluded from live execution.

`typed-triage` currently supports the operational snapshot contract. `replay` imports recorded outputs and their original observation time/bindings. A genuinely different workload needs its own task adapter, verifier and rubric; the runner does not infer ground truth from generic JSON validity. Add a reviewed built-in adapter and boundary tests in this repository; arbitrary shell/plugin code in manifests is rejected. Freeze again after code changes. The `heldout` split rejects declared synthetic or exposed cases, but actual non-contamination still needs an independently managed case registry.

Exact-output grades include candidate ID, profile hash, procedure revision, input hash, output hash and provenance. Missing, duplicated or scope-incompatible grades stay AMBER. A demonstrated required quality failure stays RED even when other evidence is missing. A GREEN development screen does not make a configuration operationally eligible.

## Qualification requirements

`contracts/qualification-standards.json` defines the broader gates. Add task-specific measurements for fresh held-out quality, adversarial/scoped authority behavior, throughput/latency/resource use at load, cold starts, cancellation/restart/idempotency/cleanup, authenticated provenance, exact product/model/hardware support and value against a baseline. These operational gates deliberately stay AMBER in this local runner. It cannot promote a workload to production.

Use deterministic and operator baselines before model comparisons. Freeze one factor at a time where feasible. Keep dataset, context/output budgets, quantization, hardware and concurrency comparable; when they differ, report configuration comparisons rather than a causal model-weight effect. Report case counts and uncertainty, not merely average scores. Repeats of four exposed cases do not establish broad reliability.

The Red Hat deployment target is a version-matched OpenShift AI pipeline with isolated jobs, MaaS/RHCL access, task-specific evaluation, TrustyAI LM-Eval where supported, and GuideLLM plus runtime telemetry. The first live integration is an isolated OpenShift Job in `folsom-agent-testbed`, not a submitted Data Science Pipelines run. A dedicated pipeline service remains future work; the shared service in the excluded namespace will not be used. The product support matrix must be checked for the installed versions and hardware; catalog availability does not qualify this particular CPU or accelerator deployment.

Recommended model expansion: retain the existing Granite 2B and Llama 8B controls; then evaluate a catalog-listed Granite 8B and a similar-sized Qwen configuration. Add a larger accelerator-backed reference only after identifying supported hardware. Retrieval, reranking and multimodal models should follow workloads requiring them. No new models are installed by this pipeline. Further model providers must use dedicated approved namespaces, not `rhoai-learning`.

## Feedback and training

Failure records go to quarantine for independent adjudication, attribution and data review. No records are marked training-eligible and no training export or job exists. RL, fine-tuning and model updates are roadmap work, as requested. Held-out cases must remain evaluation-only. Improving a reward score never grants authority or proves broad task quality.

References: [Red Hat model support and validation](https://docs.redhat.com/en/documentation/red_hat_ai/3/html-single/validated_models/validated_models), [TrustyAI LM-Eval](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/2.25/html-single/monitoring_data_science_models/index), [future OpenShift AI training capabilities](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/customize_models_for_gen_ai_and_agentic_ai_applications/train-the-model-by-using-your-prepared-data_custom-models).

## Live pilot evidence

The v1 job was stopped on the user's namespace exclusion; its keys were reconciled, and no final inference count is claimed. The Granite-only v2 run retained one completed output and one adapter failure; both keys were revoked. The v3 protocol increases the inference transport timeout to 120 seconds inside the 180-second worker deadline and preserves per-trial stdout receipts. Earlier runs are retained, and the new run is not a hidden retry. HTTP timeouts do not cancel provider computation with a server-side cancellation guarantee. Final job logs and local exports are the current evidence retention path; authenticated object-store receipts and restart/resume are not implemented.
