# Cascade compression construction v1: evidence

The [declared protocol](../../docs/cascade-validation-protocol-v1.md) binds how the
live Cascade compression soak on the RHPDS infrastructure cluster becomes
validation evidence for the workload-side inference thesis. This directory
records the construction pass: the read-only structural probe, the
test-first extraction module, and the frozen artifacts produced from the
soak's retained state. Nothing here labels, reviews, adopts, evaluates or
authorizes anything, and nothing in the soak was modified: every access was
a read.

## What was constructed

- **`cascade_reference_v1.py`** — the database-free construction module
  (callers pass plain row dictionaries from the read-only capture). It
  enforces the classification-time cut, the model-facing field whitelist,
  per-value secret refusal, signal-identity uniqueness, the four
  verification strata, source-and-time-disjoint cohort splitting, the
  capability-record contract semantics with quality states that cannot be
  injected, and deterministic anchor-freeze binding.
- **`scripts/run_cascade_construction_v1.py`** — the deterministic
  extraction runner over the raw capture directory (state files, frozen
  spools, `/stats` and `/health` snapshots, anchor-proposal files).
- **`data-shape-probe.md`** — the step-zero structural probe (what the soak
  actually retains, decided before any construction code was written).
- **`tdd-red.txt` / `component-green.txt`** — the prospective test record.
- **`corpus.jsonl.gz` + `corpus-manifest.json` + `corpus-stats.json`** — the
  sanitized case corpus (115,912 cases; whitelisted model-facing fields
  only, references and provenance on the case record's reference side).
- **`capability-records.json` + `record-evidence.json`** — the measured
  capability records for each classification path the soak routes between,
  with the companion measurement evidence.
- **`anchor-freeze.json`** — the frozen anchor set (pending-validation
  taxonomy proposals, supporting gap reports, accumulated pattern sets).
- **`retention-summary.json`** — the memory formation/eviction ground truth.
- **`split-attempts.json`** — the leakage-safe split attempt (all candidate
  boundaries refused; see gaps).
- **`source-freeze.json`** — digests of every raw source capture.
- **`construction-run.json`** — the freeze record with artifact digests.
- **`reproduction.txt`** — the two-process byte-identity verification.
- **`secret-scan.txt`** — the pre-freeze scan record (per-value scan clean
  on every artifact; three raw-text pattern hits examined and documented as
  serialization artifacts and documentation references, not secrets).

## Corpus summary

Construction window: the frozen classifier-evidence spools, 2026-09-08
00:30:13 → 02:02:30 UTC (generation `classifier-evidence-gen1-frozen-20260908`),
116,400 input events across the cascade-aap and cascade-k8s instances.

| Stratum | Cases | Basis |
|---|---|---|
| shadow-verified | 1,581 | dual classification, both backends ok, soak-recorded agreement true; reference = the retained uncompressed (generative) label |
| disagreement | 1,398 | dual classification with disagreement; both positions retained, assessment unknown pending owner adjudication |
| unverified | 111,888 | 102,477 nano-compressed signals (rule-path classification, per-signal verification not retained) + 9,411 single-backend semantic classifications; weaker provenance, sampling rates recorded, never a gate basis |
| quarantined | 1,045 | event_unhealthy (soak quarantine set of 2026-09-26/27 applied); correct handling recorded as review/abstain |

488 input events (0.42%) were refused by the conservative per-value secret
scan — secrets-manager workload identifiers, credential-object operations and
probe-failure messages containing secret-like identifier runs. Refusals are
retained with per-case reasons in the corpus stats; no rule was relaxed to
keep them.

## Capability records

24 records: per instance (cascade-k8s, cascade-aap), one record per routed
path (builtin nano rules, semantic-classifier service, micro model
granite-2b-cpu, macro model granite-3-2-8b-instruct) plus per-signal-type
semantic-service records where the dual volume reaches the declared floor.
Quality comes only from shadow-verified per-type volumes (declared before
computation: ≥30 dual comparisons per type, pass rate ≥0.95 agreement):

- k8s semantic-classifier (path scope): **failed** — 3 of 8 sufficiently
  evidenced types below the pass rate (event_claimmisbound 0/1065,
  event_provisioningfailed 0/173, claim_provision_failed 88/110).
- k8s per-type: 5 passed, 3 failed, 2 unknown (below volume floor).
- aap semantic-classifier (path scope): **failed** — task_runner_on_skipped
  181/202, job_failed 0/89, task_warning 72/83; three further types below
  the volume floor stay unknown.
- builtin rules: **unknown** on both instances — no per-signal
  shadow-verified records exist for the rule path.
- micro and macro models: **unknown** on both instances — they are the
  reference side of the dual comparison, so pair agreement is circular
  evidence for them; their measured load points (p95 latency at the single
  evidenced in-flight level) are retained.

Every record carries `authorizes_execution=false` and a real-evidence origin
(`cascade-soak-construction-v1`) that the consumer's current
synthetic-only contract refuses by design; admission requires the
consumer-side contract bump its roadmap already names. `expires_at` is the
construction freeze time: these are historical measurements, not current
qualification.

## Anchor freeze

The latest pending-validation taxonomy proposal per instance
(cascade-classification-anchors-v9-proposed, activation_status
pending_validation), the supporting anchor-pipeline gap reports, and the
accumulated pattern sets (172 k8s / 75 aap / 21 knowledge patterns) are
frozen with content digests. No anchor is promoted; the transfer comparison
(lessons frozen vs withheld) is declared and not run.

## Honest gaps between the protocol's assumptions and the data

1. **The shadow-verified stratum is the margin/severity-gated dual path,
   not a random sample.** The soak's 5% suppression shadow check retains
   only aggregate counters (k8s: 12,329 checks, 0 demotions since pod
   restart; aap: 96,966 checks, 1,094 demotions = 1.128% disagreement —
   the probe brief's "0 disagreements" was the k8s figure only). The
   per-signal retained agreement path is the hybrid fallback comparison:
   low-margin or high-severity signals where both the semantic service and
   a generative model classified and both positions were kept. This is a
   selection-biased (hard-case) stratum and is labeled as such in every
   case's provenance.
2. **The declared dev/fresh split is not constructible from the retained
   window.** All domains are continuously active across the single
   ~92-minute window, so every candidate time boundary leaves a shared
   domain on both sides and `split_cohorts` refuses (all 7 declared
   boundaries refused; corpus retained undivided). A fresh cohort requires
   a later extraction of post-freeze signals — but per-signal evidence
   retention is currently off in the live generation (the rotated spool
   was never replaced), so renewal would need the soak's evidence-file
   output re-enabled by its owner.
3. **Post-September-8 per-signal records exist only in a 5,000-event
   in-memory ring buffer** served at `/classifier/comparisons`, an
   endpoint not among the protocol's permitted sources; it was not
   extracted. Live aggregates were read only from the permitted `/stats`
   endpoints and the anchor-pipeline reports.
4. **The builtin rule path has no per-signal verification records**, so its
   records stay `quality=unknown` — the honest state, not a defect.
5. **The quarantined stratum applies the current quarantine set
   retroactively** to the window (quarantine decisions of 2026-09-26/27
   postdate the spool); the quarantine metadata is retained in each case's
   provenance, and no quarantined-type case reached the dual path during
   the window.
6. **488 secret-scan refusals (0.42%)** are conservative false-positive-ish
   refusals on operational identifiers; they are dropped rather than
   scan-relaxed, with reasons retained.

## What this construction does and does not establish

It establishes: a sanitized, classification-time-cut, deterministically
reproducible corpus of real signal-classification cases from a 9-week
production soak; the soak's own retained verification outcomes organized
into declared strata; measured capability records for each routed
classification path with honest quality states (including measured
failures); and a frozen, digest-bound candidate-lesson set for transfer
measurement. It does not establish: any routing policy or evaluation
result, any promoted anchor or taxonomy, any authority to execute, current
(i.e., non-expired) qualification for selection, or any claim beyond the
retained window. The validation it enables requires its own separately
declared protocol in the consumer repository.
