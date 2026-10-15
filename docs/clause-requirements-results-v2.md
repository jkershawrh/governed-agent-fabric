# Requirements v2 result: authored diagnostics pass, the real counterexample still fails

The revised procedure returned **8/9 correct decisions**, compared with **4/9** from the unchanged v1 procedure on the same nine scenarios. V2 passed all eight authored diagnostics but repeated the unsupported answer on the original public counterexample. It fails the frozen 9/9 prerequisite, so its conditional 40-case qualification phase was not run. Confirmation40 remains unused by candidates. No reference, threshold, prompt or case changed during the experiment.

## What improved and what failed

Each arm produced three accepted automatic completions. V2 also made five correct review requests, versus one for v1. Its improvement therefore concerns uncertainty handling on authored examples, not additional automatic business completions. The unchanged lexical baseline returned 2/9 correct in each arm. All 18 model calls and 18 baseline decisions remain in the record; there are nine unique scenarios, not eighteen independent cases.

Both model procedures returned `relevant` for `CUAD-1be1b6967cd0e20c`. The public excerpt gives a notice amount without its time unit: “no less than 120 prior” to expiry. The unchanged adopted reference requires `needs_review`. V2 correctly handled shorter authored missing-unit examples, including nearby unrelated payment, cure and renewal periods, but that behavior did not carry over to the longer real excerpt. This falsifies the declared all-nine diagnostic hypothesis. It does not establish why the model failed or identify a causal distractor.

This result is a concrete reason to test realistic counterexamples alongside simple component fixtures. It does not justify more favorable labels, dropping the failed case, changing the pass threshold or spending the untouched confirmation cohort on further tuning. The [original three-way 39/40 result](three-way-qualification-results-v1.md) remains unchanged.

## Execution and integrity

The source, protocol, case bundles and runtime profile were frozen and committed at `9a23d00c01140ff9ce031a80003fdba2973fb9a0` before calls. The experiment completed without mechanical stops, unrun cases or retries. Every model response reported the frozen alias and fingerprint. All output schemas, deadlines and reported context budgets passed, with at least 31.186 seconds between a model completion and the next model start.

V1's median worker time was 1.651 seconds and maximum 5.027 seconds; v2's median was 2.277 seconds and maximum 7.557 seconds. V1 reported 5,360 prompt and 65 completion tokens; v2 reported 7,844 prompt and 69 completion tokens. Maximum reported total context was 963 and 1,239 respectively. These are paced serial development observations, not a randomized speed comparison, scale qualification or equal-capacity cost claim.

The audit verified frozen source/profile/plan/reference bindings, every trial and output digest, and agreement between raw journals and the aggregate. A second audit reproduced the summary and trials byte for byte. The pre-run 305-test suite and freeze commit's CI passed. Passing software tests do not change this model-quality RED.

A fresh external-browser check also confirmed the deployment's observed generation, one ready replica, four CPU threads, one runtime slot, zero GPU layers, matching pinned image, and CPU/memory requests and limits of four cores and 12 GiB. No GPU resource was requested. The sanitized [runtime observation](../evidence/clause-requirements-v2/runtime-observation.json) binds the downloaded deployment document, retained privately. This is current configuration/controller evidence, not per-request physical hardware attestation, process inspection, actual resource usage or load/recovery evidence. The saved CLI login remains Unauthorized; no cluster setting or credential changed.

## Next bounded experiment

The next procedure should expose the source evidence behind its decision so a separate check can reject missing or unrelated defining facts. Freeze its extraction contract, authored adversarial cases and the unchanged real counterexample before calls. Exact quotations and source offsets can establish that evidence exists; they cannot by themselves prove that it supports the decision. A guarded rejection must remain separate from a correct model answer and from an accepted business completion.

Do not promote this prompt revision as learned knowledge or as an admitted capability. Independent quality, the separate consumer's notice-day extraction task, live capacity/recovery, measured business value and fresh-case learning transfer remain unproved. Operational eligibility and execution authority remain false.

See the [frozen protocol](clause-requirements-protocol-v2.md), [all-case summary](../evidence/clause-requirements-v2/probe-results/summary.json), [all trials](../evidence/clause-requirements-v2/probe-results/trials.jsonl), [integrity and runtime statistics](../evidence/clause-requirements-v2/probe-results/integrity-check.json), and [test-first evidence](../evidence/clause-requirements-v2/README.md).
