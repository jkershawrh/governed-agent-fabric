# Fresh qualification v2: 34/40, RED

The unchanged v6 candidate failed the new 40-case qualification stage on October 15, 2026. It produced **34/40 correct final decisions**, versus **38/40 raw model decisions** and **34/40 lexical-baseline decisions**. The fixed requirement was 40/40 final correctness with all 80 planned decisions mechanically complete. Execution completed, but task quality failed; confirmation was not started. An actual [confirmation-freeze check](../evidence/fresh-clause-qualification-v2/confirmation-gate-refusal.json) refused the completed failed prerequisite before creating a directory or freeze and made zero model calls.

## Frozen before access

Commit `e4b5b0ae003d272bbcdf905be6dcd1130fe65f41` contains the [pre-run freeze](../evidence/fresh-clause-qualification-v2/pre-run-freeze.json), the [adopted v2 references](reference-adoption-results-v2.md), current sources and prerequisite bindings. Local validation passed 392 tests and that commit's CI passed before access. The candidate remained the Qwen3 4B CPU pilot with the same v6 prompt/checker and profile as the passing exposed diagnostic probe.

The run made forty model calls and forty baseline decisions, serially, with zero retries, zero omitted decisions and no mechanical stop. The minimum observed completion-to-next-start gap was 31.256085 seconds. Model identity, fingerprint, source traces, integer token accounting and declared budgets were checked. An execution exit code of zero records completion of mechanics; it does not mean the quality gate passed.

## Complete result and failure attribution

The combined procedure produced **31 automatic completions, three correct review requests and six unnecessary reviews**. Correct reviews are not automatic business completions. The baseline's 34 correct results were all automatic completions. The checker corrected one raw error and changed five otherwise correct raw decisions into failed final decisions. It made no deterministic source recovery in this cohort.

The six final failures all ended in `needs_review`, but their origins differ:

- `CUAD-051287b18ebaac14`: the model identified both governing jurisdictions. Its combined fact could not be bound through the checker's supported fact-alignment rules; the correct raw relevant decision became review-required.
- `CUAD-1e2ff3ce5cee6a26`: the excerpt describes month-to-month continuation with different notice periods for two service classes. The bounded relationship checker did not establish the cited notice relationship; a correct raw relevant decision became review-required.
- `CUAD-230e6c3cbd2f58c1`: the adopted reference is irrelevant for renewal notice, while the model treated general indefinite-term termination notice as relevant. The checker withheld acceptance but returned review rather than the reference decision. Both raw and final decisions fail this reference; this is not one of the five checker-induced failures.
- `CUAD-2e9009f40cb6a149`: a renewal term and later termination-notice sentence are separated by context. The bounded relationship check did not connect them; a correct raw relevant decision became review-required.
- `CUAD-35a0527f52fb79fc`: the source uses automatic extension and an enumerated termination condition. The relationship grammar did not support it; a correct raw relevant decision became review-required.
- `CUAD-3b7cf8db1190e132`: the source uses a hyphenated written duration while the model normalizes it to a numeric day count. The fact-binding rules did not support that form; a correct raw relevant decision became review-required.

These are post-run observations against the adopted reference policy, not new labels, legal adjudication or a validated repair. All original outputs, raw evidence, checker traces, labels and scores remain unchanged. The v6 exposed-replay and nine-case diagnostic passes remain true for those earlier scopes; they did not generalize to a qualification pass here.

## Audit and remaining scope

Two separate executions of the existing audit reconstructed identical bytes for the [summary](../evidence/fresh-clause-qualification-v2/results/summary.json), [all trial rows](../evidence/fresh-clause-qualification-v2/results/trials.jsonl) and [access claim](../evidence/fresh-clause-qualification-v2/results/access-started.json). The [integrity record](../evidence/fresh-clause-qualification-v2/integrity-check.json) records their hashes. The retained-workspace inventory found zero confirmation-case occurrences across 333 journal files and eight access receipts. This verifies that recorded inventory, not every possible external access or unknown public pretraining exposure.

Model-row elapsed time, measured from recorded start to finish, had median 7.224 seconds, nearest-rank p95 9.043 seconds and maximum 12.494 seconds. The serial pacing and these timings do not establish capacity, resource efficiency, quality under load or business value.

This qualification cohort is now consumed and exposed for development. The unchanged protocol blocks confirmation after failure. Any repair needs prospective failing tests, appropriate negative controls and a new preregistered evaluation path; this cohort cannot become fresh again. Do not use the reserved confirmation set for tuning or silently reuse it under the failed protocol.

The earlier v1 confirmation also scored 34/40, but it is a different cohort and remains a separate RED result. No capability is exported to Workload-Side Inference. Consumer quality, scale/recovery, business-value and learning-transfer gates remain AMBER. RHPDS collection or actions remain outside this stage.
