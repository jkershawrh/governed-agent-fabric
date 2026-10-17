# GLM 5.3 coding qualification — v4 results (PASSED, 30/30)

The v4 run completed all 30 cases (run-20261017T051644Z, retained in full):
**30 accepted, 0 failed, 0 critical** against gates of 27 accepted and 0
critical. Every gate cleared with margin.

## The measurement

- Model: `rits/zai-org/glm-5-3` over EnMaaS (source-in-context interface; the
  frozen prompt verbatim as the user message, the frozen workspace files as
  system context; complete-module responses applied verbatim with the
  model's statement order preserved)
- Cases: 30/30 accepted across all four task-mix categories — 8
  pure-function additions, 8 regression-bound bug fixes, 7
  contract-preserving refactors, 7 schema-validated document generations
- Critical failures: 0. No prior test was broken, no output was unbuildable,
  no test file was modified (runner-enforced by digest)
- Load point (concurrency 1, serial): input max 1,241 tokens; p95 model
  latency 54,667 ms; slowest case 238.6 s, within the 300 s budget
- The record: `glm53-coding-qual-20261017-001`, `measured_evaluation`,
  preference rank 0, observed 2026-10-17T05:29:10Z, expires
  2026-10-24T05:29:10Z (7-day validity per the protocol)
- The boundary: the record and receipt were offered through arf!'s import
  endpoint against the operator-pinned binding and **accepted** —
  `qualified_capabilities: {coding_change: [glm53-coding-qual-20261017-001]}`,
  current until expiry. The acceptance retains the boundary's own limits:
  nothing is executable, assignable or dispatched; model choice remains a
  separate human approval.

## What this establishes — and does not

Established: one measured, evidence-bound capability record for bounded
coding assistance on the frozen corpus, current for seven days, consumable
by arf!'s selection wiring as an evidence-ranked model proposal.

Not established (per the protocol): coding quality beyond this corpus;
multi-model comparison or value claims; tail latency, concurrency, failover
or cost; any human approval, dispatch or execution authority; authority
transfer to TCA or any runtime. The value question — whether evidence-ranked
selection beats the owner's fixed model choice on real daily work — requires
its own declared evaluation, now unblocked.

## Provenance of the instrument

This run followed three retained instrument corrections, each proven at the
artifact level before re-declaration: v1 (output-budget vs reasoning tokens
and the single-shot contract), v2 (a judge that crashed on valid documents),
v3 (a merge that reordered valid code). The v4 instrument is self-tested
(7 checks including both prior regressions) and the full failure-and-fix
trail is retained under `results/` with per-version results docs.
