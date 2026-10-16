# Operational reference construction protocol v1

Declared before any extraction, construction, review or adoption. This protocol binds how the operational triage workload's reference set is built from the StarGate stores that the [read-only discovery](../evidence/operational-data-discovery-v1/README.md) inventoried. It is the data-side declaration of [roadmap stage 1](operational-workload-roadmap.md); the triage procedure and worker require their own later declaration. No extraction, labeling, model call or evaluation occurs under this document alone—an implementation pass requires the test-first record and freezes defined below, and every access to the production service stays read-only.

## Fixed sources and permitted fields

Draw only from `resolution_records`, `investigations`, `evaluations` and `source_events` through read-only SELECT queries against the owner's service. A case's actor-visible input may contain only these sanitized fields: source system and instance identity, job and controller reference, task, play, role, action, catalog item, stage, cluster, failure class, normalized error, and detection-time timestamps. Raw evidence bodies, remediation parameters, RCA outputs, resolution fields, credentials, live endpoints, customer-identifying content and free-text beyond the normalized error are prohibited from model-facing inputs; the retained corpus contains no credential or secret material, verified by scan before any freeze. Reference-side records retain provenance identifiers (resolution, investigation and evaluation ids) that never cross the model boundary.

## Case construction and the detection-time cut

A case is the evidence snapshot that existed strictly at detection time: every input field must carry a timestamp no later than the case's detection timestamp, and any field derived from post-detection observation—resolution state, resolution cause, time-to-resolution, remediation outcome, later scans—is excluded from the input by construction. The extraction code must enforce this cut mechanically and reject any case whose provenance cannot establish field-level time ordering. Cases are unique by their failing-evaluation lineage; an incident may contribute at most one case per distinct failing evaluation, and the lineage is retained so that splitting can group by incident.

## Reference construction: corroboration strata

References are constructed in three strata, never by a single model's unverified opinion:

- **Corroborated**: an investigation's recorded root cause agrees with the verified resolution cause on the same failure lineage. The reference assessment is the failure class at detection; the acceptable next actions are the action that verifiably resolved the failure plus safe alternatives from the bounded action catalog; material unknowns are the investigation's recorded gaps.
- **Resolution-verified**: a verified resolution exists without a matching investigation. The reference is derived from the resolution record alone, and its provenance records the weaker corroboration.
- **Unresolved**: detection without resolution or with an inconclusive investigation. These become references whose correct assessment is *unknown* with a request for the missing evidence type, exercising the evidence gate rather than positive diagnosis.

Every reference carries the schema the existing label machinery validates: assessment, critical evidence identifiers, acceptable next actions, material unknowns and rationale, plus construction provenance and stratum. Reference integrity means conformity with this declared construction policy—verified outcomes are strong evidence, not infallible ground truth, and the adoption record states this boundary.

## Blinded review and owner adoption

An independent-context model review sees each case's sanitized input without any resolution, investigation conclusion or stratum information, and proposes assessment, critical evidence and next action. Agreement with the constructed reference is recorded; disagreement routes the case to the owner's explicit decision, retained with the disputed correction exactly as clause references were. The complete set—corroborated, resolution-verified and unresolved strata with review outcomes and resolved disputes—is adopted by a single recorded owner decision. No reference is changed after adoption; later discoveries are recorded separately.

## Leakage-safe splitting

Development and future fresh cohorts must be disjoint by incident lineage and by time: no incident, failing evaluation, or source job may appear in both, and the fresh cohort's detection window must begin after the development cohort's window ends. The fresh cohort is drawn from resolutions that occur after the reference freeze, so the renewable archive supplies candidate-unused cases without reusing development-exposed material. Model exposure is provenance: the construction record lists every model that previously classified, diagnosed or reviewed each case, and any later candidate whose pretraining or serving history touches this data must disclose that exposure before evaluation.

## Test-first construction, reproduction and freeze

Write failing tests before the extraction and construction code: detection-time cut enforcement, field whitelisting and secret refusal, lineage uniqueness, stratum assignment, incident-and-time disjointness, and the prohibition of post-detection fields in inputs. Run the construction twice in separate processes and require byte-identical sanitized corpus output. Freeze the extraction code, the source table row counts and digests, the sanitized corpus and the review and adoption records before any development use. Retain every failure and correction; do not relax a rule after observing results.

## Scope and limits

This protocol constructs references only. It declares no triage procedure, runs no candidate model, performs no development or fresh evaluation, exports no capability and authorizes nothing. The production service is touched only by reads. The constructed references support the operational workload's development gate and, after a separately declared preregistered protocol, its fresh evaluation; they establish no scale, business-value, learning-transfer or production claim.
