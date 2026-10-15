# Governed Agent Fabric

**Establish which inference capabilities can do a job, under which conditions, with evidence that can be checked.**

Platform and application teams need more than an available model endpoint. They need to know whether a particular procedure, model and runtime can produce acceptable results for a workload within its quality, data, time and capacity constraints. Fabric develops a repeatable qualification process for making that decision.

Fabric freezes the task, candidate configuration, references and acceptance criteria; compares results against credible baselines; preserves failures and uncertainty; and reports the scope of the evidence. The business objective is to reduce unsupported deployment choices and repeated evaluation work. Savings, broad reliability and production readiness remain unproved.

## What works today

This repository contains a runnable qualification pipeline and optional inference adapters. It supports deterministic controls, retained-response replay, local model execution and explicitly enabled remote endpoints. Source/input/profile bindings, bounded workers, exact-output grading and trial journals make an experiment reconstructable.

Implemented experiments include operational evidence classification, synthetic industry contracts and public-document clause classification. Each has its own contract, verifier and evidence limits. Supporting another workload requires its own definition of success and evaluation cases; JSON validity alone cannot establish task quality.

**Current stage: engineering prototype; fresh qualification failed.** The latest reviewed reference set is adopted and pinned. The new 40-case evaluation finished at **34/40 final decisions**, versus **38/40 raw model decisions**, with all 80 model/baseline decisions completed. The checker introduced five errors and corrected one. Confirmation remains unused because the fixed 40/40 gate was not met. See the [complete result](docs/fresh-clause-qualification-results-v2.md).

The [current status and next gate](docs/status.md) is the maintained source for progress, test evidence and remaining gaps. The [documentation index](docs/index.md) separates current guides from frozen protocols and historical results.

The latest [broader development test](docs/clause-broader-results-v11.md) completed all 49 requests but failed its fixed quality gate at 48/49 final decisions. It corrected a known error and introduced one unnecessary review. Subsequent [offline component work](docs/clause-term-scope-results-v1.md) adds a literal-fact instruction and a separately versioned source checker, preserving all 223 historical responses. A [combined candidate](docs/clause-combined-development-v13.md) is now implemented for a complete 73-case development evaluation; live quality and fresh independent qualification remain unproven. No capability is qualified for deployment.

## Two separate responsibilities

Fabric asks: **what has this capability demonstrated, under exactly which conditions?**

[Workload-Side Inference](https://github.com/jkershawrh/sdavl-inference-pool) asks: **which evidenced capability fits this task now, and did its answer satisfy the task?**

The repositories remain separate. Their proposed interface is a versioned capability record; no measured record exporter or live consumer connection exists yet. Qualification does not establish present availability, reserve capacity or grant execution authority. See the [product definition](docs/product-definition.md).

## Agnostic contracts, explicit adapters

The qualification boundary binds workload, rubric, procedure, model, runtime, hardware, budgets, load and data scope. Provider addresses and model choices belong in candidate profiles and adapters. Red Hat/OpenShift and MaaS are exercised integration contexts, not prerequisites for the offline pipeline or the separate consumer.

A model or hardware label is not proof of physical configuration. A serial experiment is not scale qualification. Production eligibility still requires fresh quality, measured operating conditions, load/recovery evidence and the intended environment's controls. `rhoai-learning` and its shared services remain excluded from current live execution; retained deployment manifests describe historical experiments.

## Run locally

Use Python 3.12 from the repository root:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
mkdir -p runs
.venv/bin/python workload_pipeline.py freeze --manifest contracts/workload-suite.json --output runs/example-frozen.json
.venv/bin/python workload_pipeline.py run --bundle runs/example-frozen.json --output-dir runs/example
```

Choose new output paths each time. The seed suite intentionally exits **2 (RED)** because retained model-quality failures remain failures. Exit 3 means AMBER; exit 0 means all reported gates pass for their declared scope. No exit code grants permission to act. This example makes no new model calls.

The [pipeline guide](WORKLOAD-PIPELINE.md) explains adapters, workload onboarding, outputs and limits. Live adapters require explicit enablement and runtime-only credentials; never commit credentials or apply a historical deployment manifest as though it were a current deployment recommendation.

## Read next

- [Current status, evidence and remaining gates](docs/status.md)
- [Business responsibility and validation criteria](docs/product-definition.md)
- [Complete documentation index and historical evidence](docs/index.md)
- [Engineering discipline: TDD, evaluation-driven development, contracts, behaviors and component checks](CONTRIBUTING.md)
- [Qualification standards](contracts/qualification-standards.json) and [engineering rubric](contracts/rubric.json)

GREEN applies only to the measured scope. RED failures remain visible; AMBER unknowns remain unknown. No training, automatic memory promotion, fleet controller or production release is implemented by this qualification pipeline.
