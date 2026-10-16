# Cascade compression validation protocol v1

Declared before any extraction, construction or evaluation. This protocol binds how the live Cascade compression soak on the RHPDS infrastructure cluster becomes validation evidence for the workload-side inference thesis: a sanitized corpus of real signal-classification cases with shadow-verified references, real capability records measured per classifier path, and a frozen candidate-lesson stream for transfer measurement. It is the construction declaration for a third workload through the qualification machinery. Nothing here modifies the soak, retrains a classifier, promotes a capability or authorizes execution; every access to the production service is read-only.

## Fixed sources and permitted fields

Draw only from the Cascade namespace's running services and retained state, read-only: the service `/health` and `/stats` endpoints, the JSON state files on the Ceph-backed persistent volumes (`cascade-k8s`, `cascade-aap`, `cascade-knowledge`, `cascade-memory`, the memory digest and the frozen classifier-evidence spools), and the anchor-proposal records. A model-facing case input may contain only signal fields as they existed at classification time: source collector identity, domain, signal type, payload text, timestamps and source-cluster metadata. Post-classification facts—assigned class, classification confidence, compression decision, shadow-check outcome, memory formation or eviction, federation history—are prohibited from model-facing inputs and retained only on the reference and provenance side. Credentials, endpoint URLs beyond source identity, and any secret material are excluded by construction and verified by scan before any freeze.

## Case construction and the classification-time cut

A case is one signal at the moment it entered classification: every input field must be bound to a timestamp no later than the signal's classification time, and the extraction must reject any case whose provenance cannot establish that ordering. Cases are unique by signal identity within a domain; the collector cycle and domain lineage are retained so splitting can group by source and time. The soak's successive migration generations are treated as distinct observation regimes and recorded in provenance; a case never mixes fields across generations.

## Reference construction: verification strata

References come from the soak's own verification machinery, never from a single classifier's unverified opinion:

- **Shadow-verified**: the sampled uncompressed-classification agreement path. Where a signal's compression decision was shadow-checked and agreed, the retained uncompressed classification is the reference and the check is the provenance. This is the strongest stratum and the primary one.
- **Disagreement**: any shadow-check disagreement becomes a reference only after owner adjudication of the disputed classification, retained with both positions. The current soak reports zero disagreements; the protocol binds their handling regardless.
- **Unverified**: classified-and-retained signals outside the shadow sample. These may supplement strata only as clearly marked weaker-provenance references with the sampling rate recorded, and never as the primary basis of any gate.
- **Quarantined**: signal types the soak itself quarantined are treated as known-difficult references whose correct handling is review or abstention, not silent classification.

## Capability-record construction

Build measured records for each classification capability the soak actually routes between—the builtin rule path, the local semantic-classifier service, and the configured micro and macro model paths—conforming to the consumer's [draft capability contract](https://github.com/jkershawrh/sdavl-inference-pool/blob/main/docs/capability-record-draft.md) semantics. Each record binds: the exact classifier identity and configuration digest, the applicable signal domain and type scope, the measured quality state from the shadow-verified stratum (agreement rate per signal type at the observed volumes), the observed load points (sustained signals-per-second regimes with measured outcomes), validity interval, and preference rank as data. Every record carries `authorizes_execution=false`. A record version with a real-evidence origin replaces the synthetic origin marker through an explicit contract bump in the consumer repository, exercised by the byte-level fixture and compatibility/refusal checks already named in the consumer roadmap. Records with insufficient shadow-verified volume per signal type stay `quality=unknown`; unknown is never promoted.

## The transfer stream: frozen anchors and retention history

The anchor pipeline's `pending_validation` taxonomy proposals and the accumulated pattern set are candidate lessons, not adopted ones. Freeze the current proposals and their supporting pattern evidence before any evaluation; measure their effect on later fresh signals as a declared transfer comparison (lessons frozen vs. withheld, identical inputs otherwise), with harmful-transfer, abstention and overhead counted. The memory formation and eviction history provides the retention ground truth: which patterns the machinery itself kept, evicted or rejected at capacity, and why. No anchor is promoted to a governing taxonomy except by an explicit owner decision recorded after the transfer measurement.

## Leakage-safe splitting and renewal

Development and fresh cohorts are disjoint by source-collector domain and time: no source domain's signals from the same continuous window appear in both, and the fresh cohort's window begins after the development window ends. Because the soak generates signals continuously, fresh cohorts are renewable: a later fresh evaluation draws from signals that occurred after the previous freeze, giving candidate-unused cases without reuse. Model exposure is provenance: the construction record lists which classifier paths classified each case, and any evaluation candidate model that previously classified the same signals must disclose that exposure.

## Test-first construction, reproduction and freeze

Write failing tests before the extraction and construction code: classification-time cut enforcement, field whitelisting and secret refusal, signal-identity uniqueness, verification-stratum assignment, record-contract conformance including the refusal of insufficient-evidence promotion, source-and-time disjointness, and anchor freeze binding. Run the construction twice in separate processes and require byte-identical sanitized output. Freeze the extraction code, source state-file digests, the sanitized corpus, the capability records and the frozen anchor set before any evaluation use. Retain every failure and correction; do not relax a rule after observing results.

## Scope and limits

This protocol constructs evidence only. It declares no routing policy, runs no evaluation, modifies nothing in the soak, and grants no authority. The validation it enables—the consumer's adaptive routing of real signals with real records against fixed-classifier baselines, measuring compression quality, cost per signal, quarantine and reviewer effort—requires its own separately declared protocol in the consumer repository after the records exist. The evidence is internal operational reality: real production telemetry from the owner's own clusters, which is the intended RHPDS validation scope, not a public-data claim. Scale, business value beyond this workload, learning transfer and production readiness remain separately gated.
