# Renewal decision experiment v8: implementation and pre-run record

The [protocol](../../docs/clause-decision-experiment-v8.md) declares a paired comparison of the original evidence prompt and a revised renewal decision policy, both using the unchanged v7 checker. The twelve authored cases and two consumed public cases are exposed development inputs. The planned denominator is fourteen cases, twenty-eight model attempts and fourteen lexical baseline decisions. This experiment does not use reserved confirmation cases or qualify a consumer capability.

`initial-*` retains the protocol, cases, transport scaffold and tests before implementation. `component-red.*` records three actual behavioral failures (old checker dispatch, wrong prompt routing and missing arm/enablement refusal) and six missing-interface errors across eleven tests. Missing-interface errors are not represented as semantic or behavioral proof. `implementation-check-1.*` retains the first eleven-test pass.

`boundary-red-*` and `boundary-red.*` retain subsequent prospective controls for profile/destination attribution, claim schema, aware timestamps and optional provider usage details. That run had six failed assertions and one usage-handling error before repair. `component-green.*` records fourteen final component tests passing. These checks cover transport, contracts, claims, reconstruction, pacing and deadlines. They cannot establish that the new prompt makes correct semantic decisions.

`full-suite.*` records all 425 repository tests passing, with source hashes and runtime. `preflight-matrix.json` separates engineering evidence from the unrun live hypothesis. `catalog-preflight.json` records authenticated visibility of the selected CPU alias with zero completion calls. It is not evidence of current capacity, physical CPU identity or a returned completion fingerprint.

The implementation and `pre-run-freeze.json` must be committed and pass CI before the separately claimed live attempt. The freeze binds sources, cases, exact message digests, profile and fixed budgets. Runtime credentials and the endpoint remain in private local configuration. A changed frozen source, a second claim, a mechanical failure or an incomplete audit cannot be passed off as a quality success.

The original fresh qualification remains RED at 34/40, v7 remains a 39/40 exposed replay result, and all four consumer product gates remain AMBER. Later experiment results belong in a separate result record; this pre-run note does not predict them.

## Completed paired attempt — October 15, 2026

The [completed result](../../docs/clause-decision-results-v8.md) is RED: treatment 13/14, control 12/14, against the fixed 14/14 treatment threshold. All 28 model attempts completed, with no retries and no control-correct regressions. Treatment corrected the known public generic-termination error; both arms missed the authored automatic-continuation expectation. Original labels and all earlier scores are unchanged.

`results/` retains the full summary, rows and atomic claim. `audit-invocation.py.txt` records the zero-inference orchestration; `integrity-check.json` binds two identical audit reconstructions, the pre-run CI result, sources, timings and failure attribution. The conditional broader protocol was declared before this paired result and is still unrun because its prerequisite failed. Separate semantic review does not retroactively adopt new labels or promote this failed stage.

`broader-protocol-declaration.json` retains the local declaration time and both draft hashes; `broader-protocol-first-draft.md.txt` preserves the original draft bytes. The wording correction narrowed the scope description to the declared 49-case boundary without changing cases or thresholds. Its local timestamp records preparation order, not an external timestamp attestation. `publication-checks.json` records the later documentation and regression checks, separately from the frozen pre-run evidence.
