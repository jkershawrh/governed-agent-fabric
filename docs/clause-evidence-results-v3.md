# Source evidence v3: real omission caught, two unnecessary reviews remain

The frozen nine-case diagnostic completed all nine model calls and nine baseline decisions. The combined model/checker procedure returned **7/9 correct decisions**: one accepted automatic completion and six correct review requests. The raw model returned **4/9 correct**. Seven guard interventions corrected five wrong raw answers but converted two correct raw answers into unnecessary reviews. The unchanged lexical baseline scored 2/9. V3 fails its frozen 9/9 gate, so its conditional qualification phase was not run; confirmation remains unused.

The original public counterexample `CUAD-1be1b6967cd0e20c` now correctly routes to review. The raw model still claimed relevant and supplied a fact without a time unit. The separate check rejected that incomplete fact. This is a successful guard intervention, not correct raw-model reasoning. The other four corrections rejected claimed durations that did not appear in the quoted evidence.

The two regressions were `AUTHORED-unit-present` and `AUTHORED-explicit-months`. The model quoted short duration fragments that were exact source text, but omitted the earlier notice/non-renewal wording. The checker assessed only the quotation and rejected the relationship. Both cases are answerable and remain failures. Review routing is not automatic completion, and a checker that rejects everything would fail these same criteria.

## Integrity and operating scope

Source, schemas, profile and both conditional phase plans were committed at `22178d6358d2c953df1abc3af7be739e3d50bf61` before calls. The audit reconstructed every model evidence check from its original input and response, verified frozen source/profile/plan/reference/output bindings and matched the complete trial journals. A second audit reproduced summary and trials byte for byte. All nine responses reported the expected alias and fingerprint; there were no mechanical failures, unrun cases or retries. The minimum observed interval after a model completion was 31.187 seconds.

Median worker time was 3.274 seconds and maximum 7.932 seconds. Reported usage totaled 5,090 prompt and 300 completion tokens, with maximum total context 975. V3's explicitly frozen output budget was 128 tokens, versus the earlier decision-only 64. These are paced serial observations, not equal-cost, scale or business-value evidence. The pre-run 322-test suite and freeze commit's CI passed; that software result does not change this diagnostic RED.

## Next repair

Test a separate version that uses the exact quotation's source offsets to inspect its surrounding source sentence. The model's quotation and fact must remain unchanged and literal; context must also be an exact recorded source span. Missing or invented facts, cross-clause payment/cure periods and unrelated incorporation jurisdictions must still be rejected. Preserve v3 and compare raw and checked outcomes separately. A replay of these exposed responses can test the checker repair but cannot substitute for a new live procedure evaluation or untouched confirmation.

The procedure is still workload-specific, with bounded lexical relationship checks rather than general semantic entailment. No consumer capability, fresh independent quality, scale/recovery, business-value, learning-transfer or RHPDS gate is promoted.

See the [frozen protocol](clause-evidence-protocol-v3.md), [complete summary](../evidence/clause-evidence-v3/probe-results/summary.json), [all trials](../evidence/clause-evidence-v3/probe-results/trials.jsonl), [integrity check](../evidence/clause-evidence-v3/probe-results/integrity-check.json) and [test-first evidence](../evidence/clause-evidence-v3/README.md).
