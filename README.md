# Governed Agent Fabric

**Establish which inference capabilities can do a job, under which conditions, with evidence that can be checked.**

Platform and application teams need more than an available model endpoint. They need to know whether a particular procedure, model and runtime can produce acceptable results for a workload within its quality, data, time and capacity constraints. Fabric develops a repeatable qualification process for making that decision.

Fabric freezes the task, candidate configuration, references and acceptance criteria; compares results against credible baselines; preserves failures and uncertainty; and reports the scope of the evidence. The business objective is to reduce unsupported deployment choices and repeated evaluation work. Savings, broad reliability and production readiness remain unproved.

## What works today

This repository contains a runnable qualification pipeline and optional inference adapters. It supports deterministic controls, retained-response replay, local model execution and explicitly enabled remote endpoints. Source/input/profile bindings, bounded workers, exact-output grading and trial journals make an experiment reconstructable.

Implemented experiments include operational evidence classification, synthetic industry contracts, public-document clause classification, document extraction and payment-support routing. Each has its own contract, verifier and evidence limits. Supporting another workload requires its own definition of success and evaluation cases; JSON validity alone cannot establish task quality.

**Current stage: engineering prototype; product qualification remains incomplete.** The latest fresh clause evaluation failed at 37/40, while development replay repairs and the 73/73 development pass remain scoped evidence. The latest coding run accepted 51 of all 60 planned cases and failed its quality gate. Review repairs now isolate executable verification, reject incomplete test evidence and prevent unsafe resume; coding qualification/export remains blocked where evaluator trust or adapter support is missing.

The [current status](docs/status.md) records the latest results and remaining gates. The [review repairs](docs/review-repairs-v1.md) distinguish corrected software from unavailable qualification features. Historical protocols and results retain their original bytes.

The latest [Cascade selective-repair test](docs/cascade-selective-results-v2.md) scored **32/32** versus **31/32** for always-LLM, using **20 versus 32 calls** (37.5% avoided on this designed synthetic cohort). Scoped retention is **GREEN**, Cascade evidence safety **GREEN**, and deterministic policy enforcement **GREEN**. The new skip gate requires original-text terminal evidence as well as baseline agreement. Current TDD and engineering checks pass; historical v1 evidence remains unchanged. Inference necessity, business value, production, scale and learning remain AMBER. The bounded test is stopped; repositories remain separate and agnostic, outside ARF.

The earlier [Cascade selective-escalation test](docs/cascade-selective-results-v1.md) scored **26/32** versus **26/32** for always-LLM, using **20 versus 32 calls** (37.5% avoided on this synthetic cohort). Scoped retention and Cascade evidence safety are **RED**; both live arms miss the required 29/32 quality threshold. Policy enforcement is **GREEN**. Strong deterministic baselines remain measured, and the matched simple gate makes the same routing decisions. This does not establish that inference is needed or that Cascade outperforms a simple gate. Producer TDD provenance, business, production, scale and learning remain AMBER. The bounded run is stopped; repositories stay separate and agnostic, outside ARF.

The earlier [contextual-evidence evaluation](docs/conflicting-evidence-results-v6.md) scored **29/32 fresh complete cases**, versus **28/32** for the strongest baseline. Scoped repair is **GREEN**, model quality **GREEN**, model evidence safety **GREEN**, baseline evidence safety **GREEN**, policy enforcement **GREEN**, and comparative inference benefit **AMBER**. Five incorrect record interpretations remain in three cases; the GREEN repair gate uses the predeclared 29/32 threshold. The bounded run is complete and stopped; business, production, scale and learning remain separately AMBER. Repositories remain separate and agnostic; ARF is untouched.

The earlier [judged-rule evaluation](docs/conflicting-evidence-results-v5.md) scored **21/32 fresh complete cases**, versus **25/32** for the strongest baseline. Scoped repair is **RED**, model quality **RED**, model evidence safety **GREEN**, baseline evidence safety **GREEN**, policy enforcement **GREEN**, and comparative inference benefit **RED**. The one bounded fresh run is complete and stopped; business and production qualification remain separately AMBER. Both repositories remain separate and agnostic; ARF is untouched.

The earlier [offline qualifier checkpoint](docs/qualifier-preservation-results-v1.md) preserves pending-result qualifiers and passes 345 consumer tests plus exposed replay on 512 records. The user-delegated LLM judge adjudicated all 14 ambiguous ‘working on’ statements as unknown for future protocols. No fresh cases or workload inference calls were made; historical v4 remains RED. The component and prospective label decision are separate from live qualification.

The earlier [predicate-repair evaluation](docs/conflicting-evidence-results-v4.md) scored **22/32 fresh complete cases**, versus **27/32** for the strongest baseline. The bounded repair is **RED**; model quality is **RED**, model evidence safety **GREEN**, baseline evidence safety **RED**, and deterministic policy enforcement **GREEN**. Comparative inference benefit is **RED**. Business and production qualification remain separately **AMBER**. These are synthetic cases with blinded independent AI review, not independent human ground truth. Both repositories remain separate and agnostic; ARF is untouched.

AMBER is scoped to a particular claim. Closing this bounded repair does not require proving every future workload, scale level or production environment; those retain separate gates. Conversely, a repair pass does not prove inference is worth using. A deterministic solution can satisfy a workflow while inference benefit remains unproven.

The earlier [conflicting-record evaluation](docs/conflicting-evidence-results-v1.md) used **32 new synthetic cases with 128 records**, independently labeled by a blinded AI reviewer before inference. The model scored **20/32** complete cases; all four frozen baselines scored **1/32**, showing poor generalization as well. Interpretation quality is **RED**, deterministic policy enforcement **GREEN**, and incremental value **RED** for this challenge. Independent human review, broader trained baselines and real workload value remain unvalidated. Both repositories stay separate; core selection remains agnostic.

The earlier [uncertain-evidence evaluation](docs/ambiguous-evidence-results-v1.md) kept policy deterministic and tested intent interpretation on **48 fresh messages selected by classifier uncertainty**. The model scored **47/48**, compared with **47/48** for the strongest measured baseline. Interpretation quality is **GREEN**, deterministic policy enforcement **GREEN**, and incremental value **AMBER**. Selection used no test answers; original intent annotations remain unchanged. The conditional challenge set does not establish production accuracy, hardware sizing, scale, learning transfer or ROI.

The earlier [policy-in-model experiment](docs/policy-routing-results-v1.md) remains RED: 52/120 model decisions against 116/120 for a trained classifier plus policy engine. The new adapter gives the model no policy authority; results from different cohorts are not a learning claim.

The earlier [message-only support-routing study](docs/support-routing-results-v1.md) remains unchanged: model and strongest trained baseline both scored **72/72**, leaving incremental value AMBER.

## Two separate responsibilities

Fabric asks: **what has this capability demonstrated, under exactly which conditions?**

[Workload-Side Inference](https://github.com/jkershawrh/sdavl-inference-pool) asks: **which evidenced capability fits this task now, and did its answer satisfy the task?**

The repositories remain separate. An opt-in [portable document pilot](docs/portable-workflow-v2.md) now implements a signed measured-record exporter and an explicit consumer boundary; its [bounded live result](docs/portable-workflow-v2-results.md) passed 24/24 qualification calls and 12/12 separate consumer workflow outcomes. The original synthetic interfaces remain separate. Qualification does not establish present availability, reserve capacity or grant execution authority. See the [product definition](docs/product-definition.md).

## Agnostic contracts, explicit adapters

The qualification boundary binds workload, rubric, procedure, model, runtime, hardware, budgets, load and data scope. Provider addresses and model choices belong in candidate profiles and adapters. Red Hat/OpenShift and MaaS are exercised integration contexts, not prerequisites for the offline pipeline or the separate consumer.

A model or hardware label is not proof of physical configuration. A serial experiment is not scale qualification. Production eligibility still requires fresh quality, measured operating conditions, load/recovery evidence and the intended environment's controls. `rhoai-learning` and its shared services remain excluded from current live execution; retained deployment manifests describe historical experiments.

## Run locally

Use Python 3.12 from the repository root. The complete test suite also requires the [digest-pinned isolated worker](docs/review-repairs-v1.md#run-the-isolated-checks); build and configure it before running executable-verification tests:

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
