# Operational data discovery: StarGate read-only inventory

Read-only discovery performed October 16, 2026 against the owner's StarGate service in its `stargate` namespace on the production RHPDS infrastructure cluster, at the owner's direction. Access used the owner's cluster credentials and the service's own admin API key; no key or credential is retained in this repository. No cluster resource was created, modified or deleted; no workload action was taken; all queries were reads. This record contains only counts, schema field names and access observations—no operational event content, lab identifiers or incident details.

## What StarGate is

A running operational-intelligence service (API, scheduler, scanners, a Babylon worker, a deepfield root-cause engine, a shadow-evaluation loop and PostgreSQL 15) that continuously scans RHPDS platform clusters, ingests automation evaluation events, proposes failure classifications with an LLM (granite-3-2-8b-instruct), runs bounded investigations with tool calls, proposes remediations into an approval queue, and tracks resolutions. It has been collecting for roughly five months.

## Inventory (approximate catalog row counts, read-only)

| Store | Approx. rows | Role for the operational workload |
|---|---|---|
| evidence | 47.3M | Raw scan/probe evidence |
| evaluations | 4.2M | Automation evaluation outcomes (pass/fail/warn) |
| glx_routing_decisions | 2.4M | Routing decisions |
| glx_classifications | 1.9M | Failure classifications |
| event_log | 1.2M | Delivered events (57k failures among them) |
| stages / runs | 1.1M / 329k | Pipeline stages and runs |
| glx_hypotheses | 883k | Diagnostic hypotheses |
| source_events | 26k | The controller/job failure events the consumer's memory adapter consumes |
| llm_metrics | 17.7k | LLM cost/quality metrics |
| pending_actions | 15.9k | Remediation approval queue |
| resolution_records | 7,339 | Verified outcomes: failure→resolved pairs with resolution type, actor, action, TTR and audit evidence |
| investigations | 1,807 | Full diagnosis records: analysis, tool calls, root cause, remediation suggestion, trust dimensions, cost, review state |
| proposed_classifications | 487 | LLM proposals with confidence and review fields, all pending |
| glx_learned_patterns | 31 | Learned failure patterns |

## Built but unused: the adjudication layer

The human ground-truth machinery exists and is empty: `llm_feedback` (0 rows), `knowledge_entries` (0), `trend_signals` (0), zero reviewed classification proposals, zero entries in the LLM ground-truth store, and the investigation review fields (`review_state`, `reviewed_by`, `reviewed_at`) are unpopulated. The reference-labeling pipeline is the missing input, exactly as the [operational roadmap](../../docs/operational-workload-roadmap.md) predicted.

## Assessment against the ladder

- **Data volume**: sufficient and continuously renewable from live cluster scans—archive exhaustion is not a plausible failure mode here.
- **Reference-corpus seeds**: `resolution_records` (7,339 verified outcomes), `investigations` (1,807 with review fields), and `proposed_classifications` (487) provide the raw adjudication targets; the taxonomy includes at least a dozen failure classes (crashloop, readiness, volume binding/mount/attach, image pull, configuration, sync, resolution, deprecated API, resource exhaustion).
- **Shadow-evaluation precedent**: a shadow loop is already running with resolution tracking, which the RHPDS stage of the consumer roadmap anticipated.
- **Access scope**: read-only discovery is established; any extraction of event content into a development corpus requires a declared protocol with permitted fields, sanitization, retention and processing location agreed by the owner, and incident/time-level splitting to avoid outcome leakage.
- **Constraints**: this is a production service; all future access stays read-only until a separately authorized protocol exists.

## Remediation scope, verified read-only

To prevent confusion about auto-execution: auto-remediation mode (`low_risk_auto`, five actions per hour) is enabled only for the owner's three ecosystem namespaces—`deepfield`, `deepfield-e2e` and `intel-rh-demo`—enabled by the owner on 2026-06-02. All other targets are approval-gated. At verification the scheduler was stopped, the auto-eligible pending queue was empty, and zero remediations had ever executed. No confidence threshold exists in the current configuration; any future expansion of auto-execution beyond the owner's own namespaces requires a declared high-confidence gate. StarGate remains a read-only data source for this repository's workload work—no remediation, execution or operational authority crosses into the SDAVL or Fabric repos.

## Next declared step (roadmap stage 1)

A prospective protocol for the triage procedure and a bounded, sanitized development corpus extracted from these stores, with operator adjudication through the existing review machinery. No extraction, labeling or model work occurs before that protocol is declared and approved.
