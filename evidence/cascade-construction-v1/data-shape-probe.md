# Cascade data-shape probe (step zero, read-only)

Structural probe performed October 16, 2026 against the `cascade-compression`
namespace on the production RHPDS infrastructure cluster, before any
extraction-construction code was written. All access was read-only (`oc exec`
file reads, `oc logs`, HTTP GET of service endpoints); nothing was created,
modified or deleted. This record contains field names, types, counts and
aggregate statistics only — no signal payload content, no credentials. A few
field values are shown where they are structural identifiers (model names,
taxonomy revisions, agent names), not payload content.

## What the soak is

Four long-running `cascade-compression` service instances (`cascade-k8s`,
`cascade-aap`, `cascade-knowledge`, `cascade-memory`), each with a JSON state
file on a Ceph-RBD PVC, fed by 15 collectors. Signals flow: collectors → nano
rule agents (deduplicate, severity_gate, contextual_noise_suppressor,
dominant_noise_suppressor, repeat_flood_suppressor, pattern_classifier) →
LLM queue (coalesced batches, single in-flight classification) → a hybrid
classifier: the local semantic-classifier service (`llm-d-sc`,
classifier_id `cascade-classification`) is authoritative when its margin
clears the hybrid thresholds (0.1 normal, 0.2 for suppressive labels,
severity gate for high/critical suppressive candidates); otherwise the
signal is escalated to a generative model and both positions are retained.
The generative slot routes by severity: `granite-2b-cpu` (micro) for
medium-and-below, `granite-3-2-8b-instruct` (macro) for high/critical
(exact split verified in the frozen spool: micro 1,592 medium-severity
fallbacks, macro 1,085 high + 2 critical on cascade-k8s). Classified
signals with important labels form memories in a bounded archive (capacity
10,000 per instance, 50,000 on cascade-memory); the anchor-pipeline CronJob
(*/15) gates on the semantic service's margin-gated rate and, when open,
writes taxonomy proposals with `activation_status: pending_validation` to
the `anchor-proposals` PVC. A 5% shadow sample of nano-suppressed signals is
re-classified by an independent model (GPU model when configured, else the
macro model) to catch false-negative suppressions; a GCL verdict loop can
demote agents (zero GCL verdicts observed on any instance).

## Where per-signal data actually exists

| Source | Location | Contents | Per-signal? | Frozen? |
|---|---|---|---|---|
| `cascade-k8s.json` | k8s pod `/state` | 7,153,759 B: 172 known_patterns (strings), 86 candidate_agents (rule dicts), 76 activated_agents, counters, memory_archive (9,289 memories, 20,000-entry rejection_set, stats), 2 quarantined_types, stats_snapshot | No (aggregates + memory records) | Live (rewritten continuously) |
| `cascade-aap.json` | aap pod `/state` | 10,776,601 B: same schema; 75 patterns, 42 candidates, 9,651 memories, no quarantines | No | Live |
| `cascade-knowledge.json` | knowledge pod `/state` | 7,974,825 B: same schema; 21 patterns, 9,594 memories, docs/git signal types | No | Live |
| `cascade-memory.json` | memory pod `/state` | 45,921,058 B: same schema; 47,715 live memories, 100,000-entry rejection_set, 50,000-entry capacity_rejections dict, formed_total 1,259,185 / evictions_total 1,211,470 | No | Live |
| `memory-digest.json` | memory pod `/state` | 7,114,126 B: list of 10,000 digested memory records (22 fields incl. evidence sub-dict) | Per-memory, not per-signal-classification | Live |
| `classifier-evidence.jsonl.1` (k8s) | k8s pod `/state` | 67,108,589 B, 61,872 lines: 52,263 `input` events + 9,609 `comparison` events | **Yes** | **Frozen since 2026-09-08 01:59** (64 MiB rotation) |
| `classifier-evidence.jsonl.1` (aap) | aap pod `/state` | 67,108,754 B, 67,381 lines: 64,137 `input` events + 3,244 `comparison` events | **Yes** | **Frozen since 2026-09-08 02:02** |
| anchor proposals | `anchor-proposals` PVC | `*-proposed-<ts>.json` (full taxonomy with `activation_status: pending_validation`) + `*-report-<ts>.json` (gate, gaps, proposed/rejected anchors) | Per-proposal | Append-only |
| `/stats`, `/health` | each service :8090 | aggregate counters incl. shadow_checks, compression_ratio, per-model usage | No | Live |

The two `.1` spools are the only retained per-signal classification records.
No active `classifier-evidence.jsonl` exists on either pod: after the
September 8 rotation the evidence-file output was not re-enabled in later
generations, so post-freeze per-signal records exist only in a 5,000-event
in-memory ring buffer served at `/classifier/comparisons` — an endpoint not
among the protocol's permitted sources, therefore not extracted.

## `input` event shape (the signal at classification entry)

Recorded by `_capture_classifier_inputs` at ingress, before LLM
classification, with the nano disposition attached. Fields:
`schema_version` (1), `event_type` ("input"), `timestamp` (UTC ISO-8601,
the classification-entry time), `signal_id` (UUID), `signal_hash` (sha256 of
the redacted signal), `survived_nano` (bool), `nano_decisions` (list of
`{agent_name, outcome, confidence, classification}`; outcomes observed:
dedupe, drop, suppress, classify, escalate), `signal` (dict).

The `signal` dict is uniform across all 116,400 input events in both spools:
`cluster` (str), `content` (dict), `labels` (`{domain: str}`), `namespace`
(str), `severity` (info/low/medium/high/critical), `signal_id`, `signal_type`
(str), `source` (str). `content` varies by collector family (pod events with
`timestamp`; k8s events with `timestamp`; gitops app summaries without a
timestamp; AAP task events with `host/play/task` and no timestamp; node
summaries; ceph health; poolboy claims; prometheus metrics). Payload message
length is bounded by the serializer (max observed 200 chars k8s, 348 aap).
In every event where `content.timestamp` exists it is ≤ the event timestamp
(0 violations in 116,400 events).

Domains in the k8s spool (10): kubernetes 39,547; babylon 4,241; gitops
3,637; poolboy 2,342; labagator 1,372; prometheus 946; stargate 73; ceph 62;
agnosticv 30; sandbox 13. The aap spool is a single domain (`aap`, 64,137).
54 distinct signal types on k8s, 29 on aap.

## `comparison` event shape (per-signal classification with verification)

Fields: `schema_version`, `event_type` ("comparison"), `timestamp` (UTC
ISO-8601), `signal_id`, `signal_hash`, `signal` (dict:
`_queue_bytes`, `content`, `namespace`, `severity`, `signal_id`,
`signal_type` — the queue-time signal), `serializer_revision`
("cascade-classifier-text-v2"), `input_hash` (sha256 of the serialized
classification text), `mode` ("hybrid"), `agreement` (bool — true only when
both backends ran, both are ok, and their labels match), `comparison_status`
(absent in the deployed September 8 build; recomputable from the backend
records), `authoritative_backend`, `final_label`, `fallback_used`,
`semantic` and `generative` (backend dicts, `null` generative when the
semantic service was authoritative).

Each backend dict: `backend`, `classifier_id`, `label`, `confidence`,
`margin`, `ranked` (list of `{label, score}`), `latency_ms`, `status`,
`error`, `error_code`, `model_revision`, `taxonomy_revision` (semantic),
`prompt_revision` (generative), `tokenizer_revision` (redacted by the
recorder), `authoritative_backend`, `fallback_used`.

Measured across both spools: semantic service model_revision
`c5f55ef419d268ba843c544dc00988d1e9878044`, taxonomy
`cascade-classification-anchors-v8-signal-derived`, prompt revisions
`eca311833cbf48a1…` (k8s) and `5e1d3d2f6f70fa66…` (aap). Labels:
routine_noise, known_pattern, needs_attention, real_incident.

## Counts that drive the construction

| Measure | cascade-k8s spool | cascade-aap spool |
|---|---|---|
| window (UTC) | 2026-09-08 01:45:36 → 01:59:15 | 2026-09-08 00:30:13 → 02:02:30 |
| input events | 52,263 | 64,137 |
| nano-suppressed (`survived_nano`=false) | 42,506 | 60,744 |
| survived to LLM classification | 9,757 | 3,393 |
| comparison events | 9,609 | 3,244 |
| dual (both backends ok) | 2,679 | 380 |
| dual agreement=true | 1,407 | 254 |
| dual agreement=false | 272 | 126 |
| semantic-authoritative (single backend) | 6,930 | 2,864 |
| semantic p50/p95 latency ms | 1.8 / 42.2 | 4.1 / 191.4 |
| generative p50/p95 latency ms | 1,524.7 / 7,466.7 | 694.8 / 5,903.6 |
| quarantined-type inputs (event_unhealthy, event_backoff) | 1,222 (1,163 + 59) | 0 |

Quarantine metadata (from `cascade-k8s.json`): `event_backoff` and
`event_unhealthy` quarantined by `dominant_noise_suppressor` on 2026-09-26/27
— after the spool window, so those types were classified normally during the
window; the current quarantine set is the soak's own later judgment that they
are known-difficult.

Live `/stats` (cascade-k8s, 2026-10-16 16:12 UTC, pod started 2026-10-13):
signals_processed 1,468,938; llm_classified 708,645; llm_noise 659,662;
llm_important 48,983; compression_ratio 0.5173; shadow_checks 12,300;
shadow_demotions 0; shadow_disagreement_rate 0.0; shadow_sample_rate 0.05;
llm_max_inflight 1. `/classifier/stats` (read during probing only; not a
permitted source for case data) reports 708,843 comparisons, 110,928
dual comparisons, 63,642 agreements / 47,286 disagreements (0.5737 agreement
rate), sc_coverage_rate 0.8435.

## Answers to the protocol's structural questions

- **(a) Per-signal records with classification-time timestamps and classifier
  identity?** Yes — in the frozen spools only. `input` events carry the
  classification-entry timestamp and the nano (rule) decisions;
  `comparison` events carry the classification-completion timestamp, both
  backend identities (model revisions, prompt revision, taxonomy revision),
  labels, confidences and latencies. Post-September-8 per-signal records are
  not retained on disk.
- **(b) Shadow-check outcomes per signal?** Partially. The hybrid
  dual-classification path (semantic vs generative on margin/severity-gated
  fallback) is retained per signal with an explicit agreement flag — this is
  the retained uncompressed-classification agreement path the protocol's
  shadow-verified stratum needs. The 5% suppression shadow sample is retained
  only as aggregate counters (12,300 checks, 0 demotions since pod start);
  its per-signal results live in a bounded in-memory buffer and are not
  persisted. The disagreement stratum is populated (398 dual disagreements
  across both spools), not zero — the "0 disagreements" figure in the probe
  brief refers to the suppression shadow sample, a different mechanism.
- **(c) Signal payload fields?** `signal.{cluster, content, labels.domain,
  namespace, severity, signal_id, signal_type, source}` with `content`
  varying by collector family (message plus type-specific facts; timestamps
  present for pod/k8s-event families, absent for gitops/AAP-task families).
- **(d) Anchor proposals?** Full taxonomy JSONs with
  `activation_status: pending_validation` on the anchor-proposals PVC,
  plus report JSONs containing the gate state, margin-gated gap clusters
  (signal_type, count, agreement_rate, margin statistics, label and
  severity distributions), LLM-proposed anchors per label, and rejected
  anchors with reasons. Proposals are written only when the margin gate
  opens (cascade-aap gate open at 16.5% margin-gated; cascade-k8s gate
  closed at 9.4%).

## Consequences for the construction (declared before extraction)

1. The case corpus draws from the frozen spools: `input` events joined with
   `comparison` events by `signal_id` (all comparison ids resolve to input
   events; 148 k8s / 150 aap survived signals have no retained comparison —
   window-boundary truncation — and stay unverified).
2. The shadow-verified stratum is the dual-agreement path (margin/severity
   gated, not the 5% random sample the protocol described); the sampling
   mechanism's divergence is recorded in the gap analysis, with the
   unverified stratum carrying the coverage rates.
3. The quarantined stratum is populated from the current quarantine set
   applied to the window (1,222 k8s cases), with quarantine timestamps
   retained in provenance.
4. All domains are continuously active across the single ~92-minute
   retained window, so no time boundary with disjoint domain sets exists:
   the declared source-and-time disjoint dev/fresh split is not
   constructible from the retained data. The module implements and tests
   the rule; the extraction records the failure and retains the corpus
   undivided.
5. Capability-record quality states draw on per-signal-type dual volumes
   from the frozen spools; the builtin rule path has no per-signal
   shadow-verified records (aggregates only) and therefore stays
   `quality=unknown`.
