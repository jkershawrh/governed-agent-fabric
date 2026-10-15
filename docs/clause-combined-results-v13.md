# Combined development v13: complete development gate GREEN

The single attempt completed all **73 model requests and 73 lexical baseline decisions** under the [fixed protocol](clause-combined-development-v13.md). Final decisions matched all **73/73 references**, with **62/73 raw model decisions** and **50/73 baseline decisions** correct. There were **57 correct automatic decisions**, **16 correct reviews**, zero unnecessary reviews and zero harmful checker changes. The complete development gate is GREEN. Fresh independent quality and all consumer product gates remain AMBER.

## Complete outcomes and preservation

The three original groups remain intact:

- All 49 prior broader cases passed, with 43 raw decisions correct, 40 automatic completions and nine correct reviews.
- All 16 additional prior paired cases passed, with 13 raw decisions correct, 12 automatic completions and four correct reviews.
- All eight authored boundary cases passed, with six raw decisions correct, five automatic completions and three correct reviews.

All 64 historically correct outcomes were preserved. The only historical final-decision change was `CUAD-1e2ff3ce5cee6a26`, which changed from the earlier unnecessary review to the expected relevant decision. The historical comparison combines prior runs; it is not a simultaneous control or a causal estimate of the prompt change.

All eleven beneficial checker changes converted incorrect raw `relevant` decisions into the expected `needs_review` decisions. The checker did not add automatic completions through those corrections. Correct review is safe routing within this rubric and still requires human work. This run does not measure reviewer effort, accepted throughput at equal capacity, cost savings or an adaptive advantage.

The [complete summary](../evidence/clause-combined-development-v13/results/summary.json), [per-case metrics](../evidence/clause-combined-development-v13/results/metrics.json) and [scoped matrix](../evidence/clause-combined-development-v13/results/post-run-matrix.json) retain every outcome and the historical failures. No case was replaced, relabeled, omitted or retried.

## Mechanics and audit

The attempt ran from 19:04:22 to 19:50:07 UTC on October 15, 2026, taking 2,744.838 seconds. All 73 workers completed; there were no mechanical failures, unrun model slots or retries. Worker durations ranged from 3.053 to 15.868 seconds, and the minimum completion-to-next-start gap was 31.333 seconds. Validated responses reported 108,276 prompt tokens and 2,454 completion tokens, totaling 110,730. These are observed serial conditions, not capacity or scale qualification.

The [two reconstruction processes](../evidence/clause-combined-development-v13/results/integrity-check.json) reproduced the original summary, all trial rows and the permanent access claim byte for byte. All 97 frozen source files remained unchanged. The claim remains consumed; a new directory or later observation does not permit another attempt.

The freeze was committed at `b08c4711c5d235bc10a9bbaa35b0e88c38938d71`, and [exact-head CI passed before access](../evidence/clause-combined-development-v13/results/ci-before-dispatch.json). Forty-five component checks and 588 repository tests passed before that access. Later source-disjoint preparation work passed 610 repository tests while preserving this candidate's 97 files. Its additional code did not participate in the live candidate.

## Next gate and limits

This result closes the declared exposed-development stage. It does not repair or regrade the earlier fresh 34/40 failure, the v11 48/49 result, the v12 prompt-only feasibility failure or the interrupted v9 attempt. Reserved v2 confirmation remains unused and excluded.

The [conditional fresh-reference v3 protocol](fresh-reference-protocol-v3.md) can proceed after this complete result and its audit evidence are published. It requires a committed preparation freeze, eighty source-disjoint cases under the fixed seed/exclusions, two matching preparation processes, independent blinded review and explicit reference adoption. No new public cohort has been selected by this result. A separately frozen fresh runner must then meet the unchanged 40/40 qualification and 40/40 confirmation requirements with this selected procedure.

Fabric has a development-validated candidate for this bounded clause experiment. No measured capability is exported or admitted by the separate consumer. Fresh independent quality, connected scale/recovery, measured business value and independent learning transfer remain AMBER. No production action, automatic memory promotion or new RHPDS/StarGate collection follows from this pass.
