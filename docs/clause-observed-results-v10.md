# Observed paired comparison v10: development gate GREEN

The [prospectively frozen repeated comparison](clause-observed-comparison-v10.md) passed its complete development gate. All 36 model requests and 18 deterministic baseline decisions completed, with zero retries, unrun slots, harmful treatment checker changes or final regressions on control-correct cases. Two separate audit processes reproduced the summary, journal and claim byte for byte; all sixty frozen source files remained unchanged.

- **Treatment:** 18/18 correct final decisions, comprising thirteen automatic completions and five correct reviews. Raw model correctness was 14/18; the unchanged checker corrected four decisions.
- **Control:** 16/18 correct final decisions, comprising twelve automatic completions and four correct reviews. Raw model correctness was 13/18; the checker corrected three decisions.
- **Lexical baseline:** 11/18 correct decisions on the same inputs and references.

Neither arm had unnecessary reviews or harmful checker changes. The treatment met the fixed 18/18 requirement and had higher final correctness than control on this complete development set. This is an observed comparison on exposed inputs, not statistical evidence of generalization, independent replication or business value. Correct reviews are not automatic business completions.

## What changed in the decisions

The visible-context treatment corrected two control errors: the omitted-antecedent continuation case correctly requested review, and the explicit post-initial-term continuation case was correctly relevant. The treatment produced one additional automatic completion and one additional correct review.

Raw-model behavior also retained a regression: on the timing-around-conclusion case, control requested review while treatment proposed relevant. The unchanged checker correctly converted that treatment proposal to review. Therefore the result supports the combined prompt-and-checker procedure; the raw treatment model did not score 18/18. The [complete case outcomes and timings](../evidence/clause-observed-comparison-v10/results/metrics.json) preserve this contrary detail.

The sixteen authored references retain the explicit v9 development adjudication; the two public references remain unchanged. Those reviewed development labels are not new human legal judgments. No label, threshold, prompt, checker or case order changed during this run.

## Execution and evidence

Freeze commit `a01798084371a37012a5e2f76f982caf4031a8cf` passed [exact-head CI](https://github.com/jkershawrh/governed-agent-fabric/actions/runs/38771087471) before access. The [pre-run validation](../evidence/clause-observed-comparison-v10/pre-run-validation.json) retains sixteen caller checks and 489 repository tests, including the initial behavioral failures.

The attempt ran from 16:44:30 to 17:05:00 UTC on October 15, 2026, approximately twenty minutes and thirty seconds. Individual worker times ranged from 2.444 to 10.165 seconds, and the smallest completion-to-next-start gap was 31.031 seconds. Total reported token use was 45,350. Every response satisfied the unchanged alias/fingerprint, schema, usage, output/context and deadline checks. This serial observation does not establish physical CPU identity, available capacity, sustained reliability or scale.

The [summary](../evidence/clause-observed-comparison-v10/results/summary.json), [complete journal](../evidence/clause-observed-comparison-v10/results/trials.jsonl), [consumed claim](../evidence/clause-observed-comparison-v10/results/experiment-started.json), [audit integrity record](../evidence/clause-observed-comparison-v10/results/integrity-check.json) and [post-run matrix](../evidence/clause-observed-comparison-v10/results/post-run-matrix.json) retain the complete result. Audit consistency is local software evidence, not provider attestation. No failure occurred, so the live run does not exercise every observer failure category or explain the earlier v9 failure.

## Gates that remain unchanged

The earlier v9 attempt remains incomplete at twelve completed calls, one failed worker and twenty-three unrun slots. Its denominator and mechanical RED are unchanged. V8 remains RED at 13/14 treatment decisions, and fresh qualification remains RED at 34/40. This new study replaces none of those results.

The next permitted work is to declare and freeze the broader 49-case development stage under this v10 prerequisite. The [already exposed inventory](../evidence/clause-observed-comparison-v10/results/conditional-broader-inventory.json) contains forty-nine distinct inputs—twenty-nine renewal-notice and twenty governing-law cases—with two inputs overlapping this comparison. Its retained prior-v7 replay remains 48/49. No broader-stage model calls have occurred, and the old conditional broader paths remain unrun.

A later fresh qualification still needs independently reviewed candidate-unused cases and its own protocol. Reserved v2 confirmation stays outside tuning and cannot bypass its failed prerequisite. Fresh independent quality, connected scale/recovery, measured business value and independent learning transfer remain AMBER. No measured capability is exported or admitted by the separate consumer, and no production or RHPDS/StarGate authority follows.
