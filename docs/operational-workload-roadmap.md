# Operational workload qualification roadmap

Maintained scoping for a possible second workload through the qualification machinery, after the public-clause ladder was [closed at archive exhaustion](../evidence/clause-qualification-closure-v1/owner-decision.json). **Status: scoped and parked.** The consumer's SDAVL work takes priority; this ladder is not active, and the StarGate service remains a read-only data source with no remediation or execution authority crossing into this repository. This is a roadmap, not a protocol: each stage below requires its own prospective declaration, test-first evidence and preregistered evaluation before it runs. Nothing here authorizes execution or imports a capability.

## The task

Operational evidence triage for platform and automation failures: given a sanitized, bounded snapshot of observed evidence (request statuses, credential states, quota and admission results, network probes, job events), classify the situation (normal, degraded, blocked, unknown), identify the critical evidence, distinguish insufficient evidence from observed failure, and choose a permitted next action from a bounded catalog—or abstain for operator review. This is the Sense→Decide step of the consumer's SDAVL loop; its read-only authorization boundary (`loop.authorize`) and investigation ledger already exist on the consumer side.

## What exists today

- **Request and decision contracts**: `operational_triage_request` v1–v3 and the typed decision baseline `typed_triage` (v3-development), a deterministic procedure over a bounded action catalog with explicit unknowns and no authority.
- **Label machinery**: `operational_eval` validates complete, corpus-bound labels from human reviewers or provenance-bound model review (`model_judge`), covering assessment, critical evidence, acceptable next actions and material unknowns. Reliability gates exist for bounded repeat trials.
- **Synthetic ground truth**: the industry emulator supplies constructed references for three record domains, explicitly scoped as engineering evidence rather than independent operational labels.
- **Pipeline integration**: the workload-neutral pipeline already runs `typed-triage`, `operational-constraints`, `evidence-constraints` and `industry-emulator` adapters with contract-bound grading.

What does not exist: a model-in-the-loop triage worker and checker chain analogous to the clause worker; an adopted reference corpus of real operational snapshots; any development or fresh gate for this workload.

## The ladder

1. **Construct the reference set.** Under the declared [reference construction protocol](operational-reference-protocol-v1.md): detection-time-cut evidence snapshots from the StarGate stores, references built from resolution-corroborated and resolution-verified outcomes plus an unresolved stratum, blinded independent-context review, and a single owner adoption. The [construction module](../evidence/operational-reference-construction-v1/README.md) is implemented with nine passing prospective checks and a 744-test repository suite; the real read-only extraction, two-process reproduction and freeze are the remaining steps of this stage.
2. **Declare the triage procedure.** A versioned protocol binding the task, rubric, input contract, bounded action catalog and the model-facing prompt, with the deterministic typed-triage baseline playing the role the lexical baseline played for clauses. Test-first worker and checker over the unchanged pipeline contracts.
3. **Pass a development gate.** Complete exposed-development evaluation with the same discipline the clause workload used: fixed denominator, beneficial/harmful checker separation, regression vetoes, single attempt, matching audits.
4. **Fresh qualification.** Candidate-unused snapshots under a preregistered protocol with a fixed correctness gate, incident-and-time-disjoint from development, and the same freeze/claim/audit controls.

## The data dependency — discovery complete

Read-only [discovery](../evidence/operational-data-discovery-v1/README.md) against the live StarGate service (October 16, 2026, at the owner's direction) confirms the data source: 4.2M automation evaluations, 26k controller/job source events, 1,807 full investigations with review fields, 7,339 verified resolution records and a running shadow-evaluation loop, continuously renewed from live cluster scans. The reference path is not manual labeling: references are constructed from verified outcomes under the [reference construction protocol](operational-reference-protocol-v1.md)—resolution-corroborated and resolution-verified strata plus an unresolved stratum for the evidence gate—followed by blinded independent-context review and one owner adoption decision, the same pattern the clause references used. Archive exhaustion is not a plausible failure mode for this workload; access discipline on the production service and the detection-time cut are the constraints. Any extraction of event content into a development corpus occurs only under that declared protocol with permitted fields, sanitization, retention and processing location agreed by the owner, and incident-and-time-level splitting to avoid outcome leakage.

## What this would establish

A second workload through the same machinery tests the agnostic thesis with evidence rather than architecture: that the qualification discipline (contracts, freezes, claims, audits, replays), the consumer's content-blind selection, and the workload-specific verification pattern generalize beyond document classification. Each workload still supplies its own success definition and references; generality of the process, not of the verifier, is the claim.

## Sequencing note

The clause workload's closure does not block this ladder. The consumer's product gates remain workload-scoped: a future operational capability record would be a separate task/rubric binding, evaluated on its own evidence, with no transfer from the clause workload's closed gates.
