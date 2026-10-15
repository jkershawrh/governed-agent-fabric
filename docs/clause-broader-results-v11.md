# Broader development v11: complete quality gate RED

The [frozen 49-case development stage](clause-broader-development-v11.md) completed every model request and lexical baseline decision. It scored **48/49 correct final decisions**, below the unchanged **49/49** requirement. One previously correct case became an unnecessary review, also failing the zero-harmful-change and prior-result-preservation requirements. Both audit reconstructions match byte for byte, all seventy-one frozen source files are unchanged, and the permanent attempt is consumed. There were no retries, unrun cases or mechanical failures.

## Complete outcomes

- **Combined procedure:** 48/49 correct final decisions, comprising 39 automatic completions and nine correct reviews. One additional review was unnecessary.
- **Raw model:** 43/49 correct decisions. The unchanged checker corrected six raw errors and introduced one final-decision error under the frozen reference policy.
- **Lexical baseline:** 36/49 correct decisions on the same inputs and references.
- **Original diagnostics:** 9/9 final and 4/9 raw, with three automatic completions and six correct reviews.
- **Consumed qualification cases:** 39/40 final and 39/40 raw, with 36 automatic completions, three correct reviews and one unnecessary review. One beneficial and one harmful checker change cancel in the aggregate but affect different cases.

The historical v7 replay was also 48/49. This run corrected its generic-termination error, `CUAD-230e6c3cbd2f58c1`, while losing the previously correct `CUAD-1e2ff3ce5cee6a26`. An unchanged aggregate score therefore hides a regression and cannot satisfy the preservation gate. The historical replay is not a simultaneous control; these observations do not establish a causal prompt advantage. All forty-nine inputs were already exposed development data.

## Failure and bounded diagnosis

The regressed case contains a primary term followed by month-to-month continuation, with separate sixty-day and 180-day notice periods. The model's raw classification was correctly `relevant`, but its fact field combined those periods into a paraphrase: `60 days for interruptible; 180 days for firm`. The unchanged checker returned `needs_review` with `fact_not_source_bound`. The task outcome fails even though refusing a fact that does not satisfy the source-binding contract is expected guard behavior. Neither the reference nor the original result is changed.

The [offline diagnosis](../evidence/clause-broader-development-v11/results/multiduration-failure-diagnosis.json) reproduces both the new refusal and the earlier accepted result. Holding the new evidence constant and supplying either literal duration separately produces an accepted relevant decision; an invented 999-day fact remains refused. These three edited fact fields are synthetic counterfactuals, not new model responses, fresh cases or a proven repair. Diagnosis began after this failure was observed while the remaining fixed cases continued; no candidate, reference or execution setting changed.

This isolates sensitivity to the fact representation. A next candidate may test an explicit single-literal-fact instruction against multi-duration and adversarial examples, while preserving the existing source guard. That remains a hypothesis. Declare its tests, complete development coverage, comparison and acceptance criteria before implementation or inference. Do not rerun this consumed attempt, relax the threshold or promote a repair from offline counterfactuals alone.

## Execution and reproducibility

Freeze commit `18f532b1451f248cdfac39fe4536b4bb8612c9c7` passed [exact-head CI](https://github.com/jkershawrh/governed-agent-fabric/actions/runs/38778588594) before access. The [pre-run record](../evidence/clause-broader-development-v11/pre-run-validation.json) retains eighteen component checks and 507 repository tests, including prospective RED evidence. The actual runtime profile matched the passed v10 profile, and the prompt and checker were unchanged.

The attempt ran from 17:38:24 to 18:09:12 UTC on October 15, 2026, approximately thirty minutes and forty-eight seconds. Worker times ranged from 3.455 to 11.355 seconds; the minimum completion-to-next-start gap was 31.128 seconds. Reported token use totaled 67,538. All completed responses satisfied the frozen schema, reported identity, usage, context/output and deadline checks. This serial observation does not establish physical CPU identity, available capacity, reliability under load or scale.

The [summary](../evidence/clause-broader-development-v11/results/summary.json), [full journal](../evidence/clause-broader-development-v11/results/trials.jsonl), [consumed claim](../evidence/clause-broader-development-v11/results/experiment-started.json), [case outcomes and timings](../evidence/clause-broader-development-v11/results/metrics.json), [audit record](../evidence/clause-broader-development-v11/results/integrity-check.json) and [post-run matrix](../evidence/clause-broader-development-v11/results/post-run-matrix.json) preserve the result. Two separate no-network reconstruction processes reproduced the summary, journal and claim bytes. This establishes local consistency, not independent provider attestation.

## Gates and next work

Engineering, completed execution mechanics and audit reconstruction are GREEN for this stage; combined development quality is RED. The earlier v10 development pass remains 18/18 treatment versus 16/18 control. V8 remains RED at 13/14; v9 retains its mechanical stop; fresh v2 qualification remains RED at 34/40. No historical score, reference or prerequisite changes.

The next work is a narrowly scoped evidence-format repair experiment, followed by complete development regression checks. A future fresh qualification requires its own preregistered protocol and independently reviewed candidate-unused cases. Reserved v2 confirmation remains unused and cannot bypass its failed prerequisite. Fresh independent quality, connected scale/recovery, measured business value and independent learning transfer remain AMBER in the separate consumer. No capability is exported or admitted, no memory is promoted, and no production or RHPDS/StarGate authority follows.
