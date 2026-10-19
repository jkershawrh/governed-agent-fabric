# Governed Agent Fabric

Status: proposed product responsibility grounded in an existing qualification runner; not a production inference controller.

## User and problem

Platform and AI enablement teams need defensible evidence about which procedure, model, runtime and hardware combinations can serve particular tasks. A working endpoint or successful demonstration is insufficient to establish quality, capacity, privacy or reliability across other workloads.

The product question is: **what has this capability demonstrated, under exactly which conditions, and what remains unknown?**

## Responsibility

Fabric freezes evaluation inputs and configurations, compares candidates with deterministic/operator baselines, binds results and grades to exact artifacts, preserves failed and inconclusive trials, and reports scoped qualification gates. The [current status](status.md) and qualification standards distinguish implemented behavior, retained evidence and remaining gaps.

The opt-in [portable pilot](portable-workflow-v2.md) implements a versioned signed capability record that preserves workload/rubric identity, configuration binding, source evidence, quality status, measured load conditions, observation time and expiry or revocation. Missing measurements remain unknown. Historical results never become current availability, a synthetic example never becomes a measured qualification, and a favorable grade never grants permission to execute.

## Boundary with Workload-Side Inference

[Workload-Side Inference](https://github.com/jkershawrh/sdavl-inference-pool) consumes qualification evidence to select a capability for a current task and check the resulting answer. It owns that consumer experiment. Fabric owns the evaluation meaning and provenance of exported records. The repositories remain separate; neither imports the other's runner or shares mutable runtime state.

The portable pilot established explicit consumer requirements, a measured-record schema, prospectively pinned issuer and compatibility tests before measurement. Its [v2 result](portable-workflow-v2-results.md) demonstrates bounded qualification and consumer execution. It exports only the declared authored-pilot scope. Current Fabric reports deliberately retain AMBER/RED gates and false operational eligibility. A new export must preserve those distinctions rather than turn a local development pass into an operational endorsement.

The OCTO demo is one possible source of evaluation results, not a required dependency. Fabric must remain independently runnable and accept other appropriately bound benchmark/workload evidence. Demo transport, framework names and hardware-specific deployment assumptions belong in optional adapters. The consumer should depend on a versioned record contract, never on the demo's internal report layout or mutable service state.

## Near-term validation

1. Reconcile the consumer's existing [draft capability contract](https://github.com/jkershawrh/sdavl-inference-pool/blob/main/docs/capability-record-draft.md) and document/clause adapters with measured producer evidence. The synthetic vocabulary remains separate; the portable measured-pilot contract and compatibility checks now exist.
2. Select one measured benchmark result whose task, rubric, model/runtime/hardware and load conditions match the intended consumer. Preserve the original report and producer identity. If no such result exists, record the gap and run an appropriately scoped evaluation.
3. Export that one result with explicit limitations, without changing existing gates. Test stale/revoked records, configuration changes, missing load evidence, failed quality, and incompatible task/rubric revisions.
4. Demonstrate that a consumer rejects unsuitable records and preserves unknowns. Keep a byte-level contract fixture and compatibility test in both repositories once the interface is agreed.

The portable pilot implements these engineering boundaries. Its measured result and remaining product gates belong in [current status](status.md); implementation alone qualifies no model or production deployment and changes no execution authority.

## Scale and value

Qualification must identify input/output sizes, tested concurrency, queue behavior, task quality under load, resource use, cold starts, interruptions and recovery. Do not extrapolate one measured point into a capacity guarantee. The current bounded concurrency evidence is not broad scale qualification.

Measure value against a credible baseline: accepted tasks within their deadline, operator effort, resource use and evaluation cost. Do not claim savings or commercial differentiation before measurement. Two repository boundaries do not yet establish two separately sellable products.

## Later RHPDS qualification through StarGate

RHPDS is the intended operational validation target after all required current gates are GREEN. The [consumer's staged roadmap](https://github.com/jkershawrh/sdavl-inference-pool/blob/main/docs/gap-closure.md#later-rhpds-validation-through-stargate) starts with read-only evidence discovery and proceeds to shadow proposals checked against independently reviewed outcomes. It does not authorize new production-data collection or actions now.

Fabric will own the separate RHPDS qualification protocol and evidence: declared data and task scope, independent reference provenance, exact configuration, credible baseline, frozen thresholds, all case outcomes and measured operating conditions. Previously exposed operational captures are development data. Current prototype passes cannot qualify unseen RHPDS workloads, and an observed error does not establish a root cause or verified fix. Production actions require a separate release and authorization decision after the intended environment's own gates are satisfied.

StarGate access and RHPDS input mappings belong in optional adapters. Qualification remains portable across evidence sources and workload families; the repositories stay separate and communicate through the versioned record boundary. This roadmap adds no runtime dependency or operational eligibility.

## Build on the OCTO effort

The user-supplied OCTO hybrid CPU/GPU demo plan and validation stories already address model performance, task quality, routing, caching, sandbox behavior, resilience and economics. Credit that work and consume agreed measurements with provenance. Fabric's proposed extension is reusable qualification evidence across consumers, not a renamed copy of the demo validation backlog. No OCTO implementation, story text or measured results are copied by this change.
