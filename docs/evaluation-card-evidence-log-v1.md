# Evaluation-card evidence log v1

Notarized qualification evidence recorded in the `fabric.evaluation-card.v1`
chain of the local are-immutable-ledger demo stack (gRPC :19292). Recorded
Oct 21, 2026. Each entry chains the exact card bytes with the card digest as
both idempotency key and input hash. Receipts are create-only files beside
each card.

| Position | Correlation (plan / source) | Producer | Verdict | Key result | Card digest |
|---|---|---|---|---|---|
| 1 | `folsom-workload-suite-v1` | governed-agent-fabric | RED | 7 systems; deterministic controls pass∧k 1.0, retained model replays 0.0 (REHEARSAL) | `464acaa26504bbc0…` |
| 2 | `industry-emulator-seed-17-n-12` | governed-agent-fabric | RED | control pair: faithful 1.0 / faulty 0.0 pass∧k across 3 industries (OFFLINE) | `6ba9c0c55b67e2bc…` |
| 3 | `agent-eval-101-triage-fixture` | agent-eval-101 | AMBER | teaching fixture: pass@k 0.75 vs pass∧k 0.25, k=5 (REHEARSAL) | `d540e5464fbad5cf…` |

Chain verification (independent proof-explorer, Oct 21, 2026):
`fabric.evaluation-card.v1` — **VALID, 3 entries, 0 tampered**.

A VEF claim citing all three cards as structured evidence sources is
validated and scored in the value-evidence-framework repository
(`examples/fabric-evaluation-cards-claim.json`, branch
`codex/evaluation-card-v1`): rating amber, value eligible false, with the
gaps "evidence confidence is below medium" and "financial assumptions are
not customer-validated" — a deliberate refusal to turn activity into ROI.

## Reading the evidence honestly

- Position 1 and 2 cards carry run-level RED verdicts and therefore derive
  `rejected`/`unverified` as VEF sources. This is correct behavior, not a
  failure: the seed suite retains real model-quality failures, and the
  industry card is RED because its faulty negative control fails — which is
  the grader working. A known policy limitation follows from this: VEF
  confidence keys on the run-level verdict and cannot yet credit a
  control-pair experiment whose negative control failed as designed.
  Per-system nuance in source derivation is future work.
- Position 3 is a teaching fixture (REHEARSAL). It is real, valid and
  honestly labeled, and it proves a second producer can emit conformant
  cards; it is not operational evidence.
- No card in this chain contains live-model results. LIVE evidence requires
  explicitly enabled inference runs, which remain future work.
- None of this authorizes execution, deployment or any financial claim.
