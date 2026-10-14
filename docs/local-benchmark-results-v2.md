# Balanced-example procedure results v2

Later source review identified a suspected reference-location/task mismatch in one original governing-law case. These historical frozen scores are unchanged; see the [proxy experiment's reference-integrity finding](proxy-benchmark-results-v1.md#reference-problem-discovered-after-the-run) before interpreting them as semantic accuracy.

Recorded 2026-10-14 against the [v2 protocol](local-benchmark-protocol-v2.md), with both case sets and plans frozen before candidate calls. The [summary and artifact hashes](../evidence/local-benchmark-v2/summary.json), [development report](../evidence/local-benchmark-v2/development/report.json), [unused-contract report](../evidence/local-benchmark-v2/confirmation/report.json) and [pre-run freeze](../evidence/local-benchmark-v2/pre-run-freeze.json) retain the complete experiment.

## Result and decision

Four balanced examples improved the three models on the original development cases, but **no model passed either category's all-correct criterion in either stage**. All 120 planned model calls completed with valid response schemas; no retries, transport failures or output truncations were reported. All 160 planned decisions, including 40 unchanged-baseline decisions, are retained.

On the original 24 development cases:

- Qwen 0.5B: **13/24**, compared with 12/24 in v1; 11 false negatives and no false positives.
- Qwen 1.5B: **15/24**, compared with 12/24; nine false negatives and no false positives.
- Granite 2B: **19/24**, compared with 14/24; five false negatives and no false positives.
- Fixed lexical baseline: **24/24**, unchanged.

On the 16 previously unused-contract public cases:

- Qwen 0.5B: **8/16**, with seven false negatives and one false positive.
- Qwen 1.5B: **10/16**, with six false negatives and no false positives.
- Granite 2B: **12/16**, with four false negatives and no false positives.
- Fixed lexical baseline: **15/16**, with one false negative. Its governing-law category passed 8/8; renewal notice failed at 7/8.

The new sample contains 14 source contracts, with zero overlap with the 21 contracts used across the original two categories. Each category contains four positive and four negative cases. Source-document exclusion applies across categories and windows. The five eligible remaining positive renewal windows were sufficient for the preregistered selection of four; no sample size was changed after selection or inference.

## What the contrary evidence means

The changed procedure reduced some errors but did not qualify these model/task combinations. The smallest model's original all-positive behavior changed to predominantly negative predictions; improvement in aggregate accuracy did not resolve the classification problem. Models still missed explicit governing-law and renewal clauses. The findings support further procedure/profile investigation, not an all-correct or adaptive-value claim.

Case `CUAD-99e756059c4acaab` also falsified the lexical baseline's transfer beyond its original sample. The annotated renewal clause expresses the requirement using “notifies”; the baseline requires the substring “notice.” All three models also missed that case. This is a retained failure, not a label change or justification to patch the baseline and re-grade the same confirmation data as fresh. Any revised baseline or model procedure needs an explicit new version and another independent evaluation.

Preserve the stronger baseline and both failed model screens. Do not export passing qualifications for these model/procedure profiles, promote candidate memory from these cases, or claim that a read-only proposal is an authorized action. No candidate is operationally eligible. The original notice-day extraction workload remains a different task with its own unclosed quality requirement.

## Scope, timing and limits

These are public CUAD cases with independently authored reference spans, not fresh customer or operational data. Training exposure is unknown. Previously unused contracts are now exposed evaluation/development data and must be excluded from subsequent fresh-case claims. References never enter model worker payloads; the visible demonstration labels belong only to authored examples. No RHPDS or StarGate data was collected.

Model/runtime identities and context/output budgets matched the frozen v1 profiles. Reported prompt token counts were at most 1,056, within the configured 2,048-token context; this observation is not independent attestation of server behavior. Post-run local inventory reported all three profiles at 100% GPU with the `llamacpp` runner. This is not CPU qualification.

Worker elapsed totals on development cases were approximately 3.1 seconds for the baseline, 12.6 for Qwen 0.5B, 24.5 for Qwen 1.5B and 46.1 for Granite. On unused-contract cases they were 2.6, 8.1, 15.7 and 28.8 seconds respectively. These serial blocks include startup/loading effects and are not controlled throughput, load, tail-latency or business-value measurements.

## Engineering evidence and next work

All **238 local tests pass**, including 12 new procedure, sampling and identity-stop tests. The retained [initial procedure RED](../evidence/local-benchmark-v2/tdd-red.json), [identity-stop RED](../evidence/local-benchmark-v2/tdd-stop-red.json), [GREEN record](../evidence/local-benchmark-v2/tdd-green.json) and [full output](../evidence/local-benchmark-v2/full-tests.txt) bind the same test-source hashes. The first group initially failed because the new APIs and adapter did not exist; the identity-stop test demonstrated that the old runner continued instead of stopping. Neither repairs historical selector TDD provenance.

The runner now stops remaining local attempts when a frozen model/runtime identity changes and retains a partial journal, frozen bundle and unrun count. The sampler supports explicit source-contract exclusions and refuses insufficient strata. These engineering improvements make subsequent evaluations more trustworthy; they do not turn failed model outputs GREEN.

The next quality experiment should investigate an evidence-producing procedure or a separately qualified stronger profile using exposed cases for development, then freeze another independent sample before confirmation. In parallel development work, the workload consumer still needs measured-record handling and bounded dispatch/admission before a connected load trial can be meaningful. Fresh workload quality, scale/recovery, business benefit and learning transfer remain open. RHPDS through StarGate remains gated on current qualification as recorded in the [product roadmap](https://github.com/jkershawrh/sdavl-inference-pool/blob/main/docs/gap-closure.md#later-rhpds-validation-through-stargate).
