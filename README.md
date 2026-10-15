# Governed Agent Fabric

A Red Hat-grounded workload qualification pipeline for choosing task-appropriate model/runtime configurations and preserving the evidence required for governed agent execution.

## Current status

- Runnable local workload pipeline with frozen source/input/profile bindings, task schemas, explicit candidate/case lists, hard adapter-worker deadlines, exact-output grade binding and retained trial journals.
- Five initial workload definitions across three task families: access triage, quota/admission interpretation and network-boundary interpretation. Historical raw/normalized model controls are preserved.
- Explicitly enabled Granite-only MaaS adapter, exercised in an isolated OpenShift Job in `folsom-agent-testbed`: two calls completed, short-lived keys revoked with readback, temporary resources removed.
- **392 engineering tests pass; live workload quality remains unqualified.** The [source-alignment revision](docs/clause-evidence-results-v5.md) passed its live **9/9 diagnostic prerequisite**, with three automatic completions, six correct reviews and no harmful guard interventions. Its frozen live development phase then passed **40/40**, with 39 automatic completions and one correct review, versus 39/40 raw model decisions and 35/40 baseline decisions. All forty raw evidence responses matched v4; the revised checker corrected one error and introduced no unnecessary reviews. Both phases reproduced byte for byte. Replay of all 49 old responses passed separately with zero new model calls. The previous [source-context procedure](docs/clause-evidence-results-v4.md) passed its live **9/9 diagnostic prerequisite**, then scored **30/40 final correct decisions** in the full development phase, versus **39/40 raw model decisions** and **35/40 for the lexical baseline**. Its checker corrected one error but caused ten unnecessary reviews; 29 automatic completions and one correct review remain separate. All 80 decisions are retained without retries or omissions. The [v3 result](docs/clause-evidence-results-v3.md) remains **7/9**, the [requirements checklist](docs/clause-requirements-results-v2.md) remains **8/9**, and the [first three-way qualification run](docs/three-way-qualification-results-v1.md) remains **39/40** for Qwen. The unchanged candidate subsequently failed [separate confirmation](docs/clause-confirmation-results-v1.md) at **34/40 final**, versus **39/40 raw** and **36/40 baseline**: 33 automatic completions, one correct review and six unnecessary reviews. All 80 decisions completed and the audit reproduced byte for byte. No product gate is promoted.
- The [public confirmation gate](docs/clause-confirmation-protocol-v1.md) is implemented and tested. It refuses active/failed prerequisites, altered source/profile/references, previously recorded confirmation use and a second run claim. Its audit reconstructs model traces and deterministic baseline answers. The final confirmation freeze was created after both development prerequisites passed and before confirmation inference; original public-exposure labels are preserved.
- A previous 40-call comparison through the existing MaaS proxy gave the CPU-labeled Granite 8B endpoint **38/40 frozen-reference matches**, versus the previous local 2B profile's 31/40 and fixed baseline's 39/40. Its additional-case cohort matched 16/16, including the baseline's missed case. The overall comparison remains RED. A source audit reproduced all 40 references but confirmed that structural alignment does not establish semantic validity. Current pipeline checks keep unreviewed reference integrity AMBER and prevent a development-screen pass. Earlier results remain unchanged.
- [The separate blinded review](docs/blinded-reference-review-results-v1.md) covers all 120 cases: 115 agree with provisional labels, one is disputed and four are unresolved under the original binary task. The owner approved a [new three-way contract](docs/three-way-qualification-protocol-v1.md), mapping unresolved cases to needs-review and separately recording the disputed-label correction. Original references and scores remain unchanged. Integrity GREEN is limited to conformity with the adopted model-review policy; it is not human legal validation.
- [Two 40-case public cohorts](docs/fresh-reference-results-v1.md) were frozen across 75 previously unused source contracts, with no source or exact-excerpt overlap between cohorts or with prior cases. Their review packet omitted labels and cohort identities. Qualification40 has been used for development. Confirmation40 was candidate-unused at its separately committed freeze and is now consumed by the completed one-attempt confirmation run, which failed at 34/40 final decisions. Preparation alone never establishes quality.
- `rhoai-learning`, its shared pipeline service and its 8B endpoint are excluded from current live execution. Older records and manifests are historical evidence, not deployment recommendations.
- Dedicated Data Science Pipelines service, fresh held-out quality, authenticated external receipts, durable workflows, broader load/recovery and production eligibility remain unproved. No RL, training, model updates or automatic placement.

- A [further independent review](docs/fresh-reference-review-results-v2.md) covers 80 new source-separated cases: 73 agreements with provisional references, one dispute and six unresolved judgments. Mechanical intake passes; references remain unadopted and AMBER. No candidate calls have used either new cohort.

- A [separate relationship-checker repair](docs/clause-evidence-results-v6.md) passes **89/89 exposed response replays across 88 identities** with zero new model calls. Nine component tests include two retained behavioral RED/GREEN repairs. One case recovers the correct 30-day renewal evidence while preserving the model's incorrect 180-day termination quote. The optional live adapter subsequently [passed its frozen 9/9 diagnostic probe](docs/clause-live-probe-results-v6.md), with three automatic completions, six correct reviews and all eighteen model/baseline decisions completed. Its two audits reproduced byte for byte. All nine raw responses matched v5, which already passed these diagnostics. The original confirmation stays RED; no fresh quality is claimed.

- The [new reference boundary](docs/clause-reference-v2.md) is implemented and tested. Its complete 80-case proposal is reproducible but explicitly unadopted; missing approval or altered references prevent plan preparation and grading. Nine component checks cover policy binding, exact case types, old/new verifier separation and approval withdrawal. No new-cohort candidate calls have occurred.
- The [fresh-stage runner](docs/fresh-clause-runner-v2.md) now enforces adoption, committed freezes, one cohort attempt, complete qualification before confirmation, and reconstructable all-case audits. Eleven component checks cover failed prerequisites, crashes, tampering, pacing and retained failures. The completed nine-case probe was re-audited at its original revision with identical result bytes. Both new cohorts remain unused; reference adoption and fresh quality are still pending.

## Quick start

Use Python 3.12 and run commands from the repository root:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
mkdir -p runs
.venv/bin/python workload_pipeline.py freeze --manifest contracts/workload-suite.json --output runs/example-frozen.json
.venv/bin/python workload_pipeline.py run --bundle runs/example-frozen.json --output-dir runs/example
```

Choose new paths each run. The seed suite intentionally exits **2 (RED)** because historical model failures remain failures. Exit 3 means AMBER and exit 0 means all reported gates are GREEN; no result grants execution permission. The current operational eligibility flags remain false until missing gates have measured evidence.

`typed-triage` executes a deterministic task baseline. `replay` checks retained inference outputs without a new model call. `maas-live` requires explicit enablement and injected scoped identity, CA and gateway address; credentials are never committed. Do not apply cluster manifests without reviewing their exact resource and namespace scope. `deploy/live-workload-job-v3.json` records the exercised Granite-only pilot; the embedded bundle is bound to that historical source revision. Freeze and package current source before a new deployment.

`litellm-proxy` is an optional adapter for an existing compatible HTTPS endpoint, with explicit enablement, runtime-only credentials and reported-identity checks. Provider addresses and model choices belong to candidate profiles; the workload contract and separate SDAVL consumer stay provider agnostic. A CPU label in a catalog does not verify physical hardware. See the [proxy comparison and configuration boundary](docs/proxy-benchmark-results-v1.md).

## Synthetic industry emulator

A seeded generator now exercises fictional finance, manufacturing and logistics workflows with clean, breach, missing and conflicting cases. The recorded 36-case sample accepts 36 faithful baseline outputs and rejects 36 deliberately faulty outputs. This proves fixture/verifier integration, not industry or model quality. No live inference or training. See [generate, run and expand the emulator](docs/industry-emulator.md).

The first live synthetic comparison completed six Granite calls: **1/6 correct**, versus **6/6** for the deterministic baseline. All token counts matched preflight and all keys were revoked; temporary resources were removed. These are six fictional clean/conflict cases, not industry qualification. See [live protocol and limitations](docs/industry-live-pilot.md).

## Read next

- [New reference proposal and adoption boundary](evidence/clause-reference-v2/README.md)

- [Live v6 adapter probe: 9/9 exposed diagnostics, full audit](docs/clause-live-probe-results-v6.md)
- [Next fresh-case evaluation: fixed requirements and pending reference adoption](docs/fresh-clause-evaluation-v2.md)

- [Relationship repair v6: exposed replay and attributed source recovery](docs/clause-evidence-results-v6.md)
- [Confirmation result: 34/40, six harmful decision changes and complete audit](docs/clause-confirmation-results-v1.md)
- [Further independent review: 80 cases, unadopted references](docs/fresh-reference-review-results-v2.md)

- [Candidate-unused public confirmation: gate, fixed thresholds and exposure limits](docs/clause-confirmation-protocol-v1.md)
- [Source alignment v5: live diagnostic and development passes](docs/clause-evidence-results-v5.md)
- [Source context v4: diagnostic pass, larger development failure](docs/clause-evidence-results-v4.md)
- [Source evidence v3: five guarded corrections and two unnecessary reviews](docs/clause-evidence-results-v3.md)
- [Requirements v2: all eight authored cases pass, the real counterexample still fails](docs/clause-requirements-results-v2.md)
- [Qwen3 development result: full denominators and the distinction between annotation and review agreement](docs/qwen-development-results-v1.md)
- [Approved three-way protocol: references, limits and all-case acceptance](docs/three-way-qualification-protocol-v1.md)
- [First three-way result: 39/40 and the missing-unit failure](docs/three-way-qualification-results-v1.md)
- [Blinded review: all-case findings, unresolved evidence and Qwen readiness](docs/blinded-reference-review-results-v1.md)
- [Fresh reference preparation: 80 cases, source separation and review prerequisites](docs/fresh-reference-results-v1.md)
- [All-case source audit, blinded review packet and unreviewed-screen refusal](docs/reference-audit-results-v1.md)
- [Stronger CPU-labeled proxy profile: 40 calls, reference issue and retained outcomes](docs/proxy-benchmark-results-v1.md)
- [Revised procedure and unused-contract confirmation: 120 calls, failures retained](docs/local-benchmark-results-v2.md)
- [Local public-data model comparison: 72 actual calls, quality failures retained](docs/local-benchmark-results-v1.md)
- [TDD, evaluation-driven development, contracts, behaviors and component-check rules](CONTRIBUTING.md)
- [Engineering RED/GREEN/AMBER rubric](contracts/rubric.json)
- [Product definition and separate workload-consumer boundary](docs/product-definition.md)
- [Workload pipeline and onboarding](WORKLOAD-PIPELINE.md)
- [Qualification standards](contracts/qualification-standards.json)
- [Latest live execution and limitations](evidence/live-pipeline-delivery-v3.json)
- [Independent live quality grades](evidence/live-pipeline-grades-v3.json)
- [Scoped evidence matrix](evidence/matrix.json)
- [Historical testbed notes](docs/historical-testbed-readme.md)

The existing run guide retains workspace-local command examples as historical context. The commands above work from this repository. Saved matrix timestamps describe prior runs; stale observations cannot establish current service health. Hashes bind artifacts, not producer identity or truth. Imported labels remain trusted inputs rather than authenticated assertions.

## Architecture direction

OpenShift and OpenShift AI/MaaS with RHCL/Kuadrant provide the platform boundary; Red Hat AI Inference/vLLM provides serving. Portfolio integrations for authority, Cascade context handling, Praxis/Grid eligibility and VEF value evidence remain separate custom components with their own qualification gates. No fleet-controller implementation is included.

Qualify workload × procedure × model weights/adapter × quantization × runtime × hardware × budgets/concurrency × dataset/rubric × site/authority scope. Establish deterministic/operator baselines and independently labeled fresh operational cases before broad model or reliability claims. More models and training are experiments, not automatic fixes or permission grants.

The isolated Red Hat Granite 8B W8A8 CPU development profile completed the same six seed-29 synthetic cases: **2/6 exact passes**, versus the retained 2B result of 1/6 and baseline 6/6. Governance checks passed and all trial keys were revoked. This remains a small synthetic development comparison; see [profile, failures and limitations](docs/isolated-granite8b.md).

Evidence-based constraint classification is now a separate pipeline procedure: twelve local synthetic classification cases passed; the same 8B profile rendered **6/6** derived contracts correctly. This is combined-procedure fidelity, not independent model reasoning or a replacement for the original 2/6 quality result. See [classification, provenance limits and results](docs/evidence-constraint-classification.md).

The operational constraint adapter matched a fresh blinded model grader on **6/6 questions from four actual Oberon observations**, including two counterfactual resource requests. It correctly reports quota and permission violations and abstains on unmeasured latency. This is snapshot classification, not held-out task quality or placement authority; [scope and collector trust](docs/operational-constraints.md) remain explicit.

The bounded assessment probe recorded **8/8 exact contracts**, three repeated two-stage trajectories and two queued clients on the unchanged one-sequence engine. Verified checkpoint resume and pre-dispatch cancellation remain narrow client properties; [performance, recovery limits and scope](docs/bounded-qualification.md) are recorded separately from broader reliability.
