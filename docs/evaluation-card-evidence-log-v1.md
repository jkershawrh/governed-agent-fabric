# Evaluation-card evidence log v1

Notarized qualification evidence in the `fabric.evaluation-card.v1` chain of
the eval-cards platform on infra01 (`eval-cards` namespace, MCP route
`mcp-eval-cards.apps.ocpv-infra01.dal12.infra.demo.redhat.com`). Entries
recorded Oct 21, 2026. Each entry chains the exact card bytes with the card
digest as both idempotency key and input hash. Receipts are create-only
files beside each card.

| Position | Correlation | Producer | Verdict | Key result | Card digest |
|---|---|---|---|---|---|
| 1 | `folsom-workload-suite-v1` | governed-agent-fabric | RED | 7 systems; controls pass∧k 1.0, retained model replays 0.0 (REHEARSAL) | `464acaa26504bbc0…` |
| 2 | `cuad-live-reliability-v1` | governeded-agent-fabric | RED | **first LIVE card**: GLM 5.3 via EnMaaS pass∧k 0.83/0.50; granite 8b infra-bound (44/48 timeouts on laptop); lexical baseline 1.0 on development data | `7db06053ff1f481c…` |
| 3 | `cuad-live-reliability-v2-deepseek` | governed-agent-fabric | RED | **controlled comparison**: DeepSeek V4.1 Flash pass∧k 0.83/0.92 vs GLM's 0.83/0.50 on identical frozen workloads; both blocked from reliability claims by incomplete trials (fail-closed) | `1e8c3b7f8564d38d…` |
| 4 | `stargate-failure-classification-ablation` | stargate | AMBER | **context ablation**: StarGate's production judge without its context scores 0.08 pass∧k vs the taxonomy regex baseline's 0.67 — the pipeline's context injection is load-bearing | `12668315f282e586…` |
| 5 | `stargate-failure-classification-production` | stargate | AMBER | **the flywheel verdict**: production judge WITH context scores pass∧k 0.9167, fully consistent at k=3, and 9/12 on paraphrased cases where the regex baseline scores 0/12 — the LLM judge is worth its calls | `0dbbf51fd3163c7f…` |

Chain verification: `fabric.evaluation-card.v1` — **VALID, 5 entries, 0
tampered** (verified Oct 21, 2026 via the platform's own `chain_status`
tool through the MCP route).

## Reading the evidence honestly

- Positions 2–3 are the first LIVE-labeled evidence on the chain. Both
  carry RED verdicts at run level; the per-system story is where the value
  lives (GLM/DeepSeek clear 90% pass@k; single incomplete trials correctly
  block reliability claims under the fail-closed rule).
- Positions 4–5 form a controlled pair on StarGate's production failure
  classifier: the same judge, same cases, same prompt — with and without
  the production context. The 8% → 92% delta measures the judge's
  dependence on the pipeline's context assembly; the 9/12-vs-0/12 delta on
  paraphrased cases measures its value over the free regex baseline.
- `granite-3-2-8b-instruct-cpu` scores 0 on the classifier card because it
  echoes the prompt's escaped `{{ }}` template braces and emits unparseable
  JSON — a format-robustness failure mode with correct class names inside,
  diagnosed from the retained raw replies and recorded as-is rather than
  post-hoc repaired.
- Granite 8b local trials in positions 2–3 are infra-bound (adapter
  timeouts on the qualification laptop), not model-quality results.
- No card in this chain authorizes execution, deployment, or any financial
  claim. References for positions 4–5 are authored taxonomy expectations,
  not independent human ground truth.

## Local development chain

The local demo ledger (`localhost:19292`) holds a parallel 4-entry chain
from platform development (seed suite, industry emulator control pair, the
101 teaching fixture, and an MCP test entry), independently verified by the
proof-explorer. It is development evidence; infra01 is the chain of record.
