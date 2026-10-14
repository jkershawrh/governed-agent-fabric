# Balanced-example procedure experiment v2

Declared before v2 candidate calls. Preserve the [v1 protocol](local-benchmark-protocol-v1.md), labels and failed results. This experiment tests a changed procedure, not a new model or a relaxed quality threshold.

## Hypothesis, comparison and stopping rule

The v1 smallest model predicted every excerpt positive, while Granite missed five of six positives in each category. Hypothesis: four short, balanced, authored examples of the requested category will improve classification over the corresponding v1 procedure. The pass criterion remains **every planned case correct**, valid output schema, unchanged model/runtime identity, no truncation and completion within the existing budget. Any wrong answer falsifies an all-correct claim for that exact procedure/profile/task. Report accuracy and false positives/negatives separately; an improvement short of all-correct stays RED.

Keep the unchanged lexical baseline on every case. A model that merely matches it has not established added business value. Do not remove the baseline or exclude difficult cases. The primary business objective remains accepted work within deadline at equal capacity, but this serial screen does not measure capacity or that objective.

Run one pass on the original 24 development cases and one on 16 previously unused-contract public cases, for all three installed models regardless of the development result. Maximum 120 model attempts plus 40 baseline decisions. No automatic retries, model download, prompt revision, label repair or replacement cases during this protocol. Stop for a changed runtime/model identity or loss of the declared local execution boundary; retain all attempted outcomes and mark unrun cases incomplete. Ordinary wrong answers remain in the run. Freeze both case sets, exact prompts, source hashes and plans before any v2 calls. If the declared unused-contract strata are insufficient, stop preparation rather than shrinking or reusing the sample.

## Procedure and contract

Adapter `ollama-local-fewshot`, procedure `local-cuad-fewshot-v2`, uses the same input category/excerpt contract, independent `public-cuad-relevance-v1` verifier and exact boolean output schema as v1. It adds four fixed user/assistant examples for the requested category: two positive and two negative, authored without quoting benchmark documents. Examples distinguish governing law from compliance/address references, and notice preventing renewal from breach/cure or simple expiry. Their labels are visible demonstrations; evaluated-case references, source annotations and expected answers remain outside the worker payload. The final user turn contains only the actual task input and category definition. No retrieval, candidate memory, label-dependent preprocessing or answer correction is introduced.

Keep all model digests, runtime 0.40.0, context 2,048, output cap 64, temperature zero, seed zero, 30-second HTTP timeout and 40-second worker budget from v1. The direct v1 adapter remains available unchanged. The new adapter refuses a mismatched procedure revision, verifier or output schema. It requires the same explicit local enablement, model identity checks and live candidate kind. The model call and raw boolean output are recorded through the existing runner. Successful mechanics never authorize execution or promote an unknown gate.

## Previously unused-contract selection

Use the same pinned official CUAD archive and expert spans, with the provenance, attribution and CC BY 4.0 terms recorded in [v1](local-benchmark-protocol-v1.md). Use `test.json`, consecutive label-blind 1,800-character windows and the unchanged full-span/partial-overlap rules. Exclude the format-inspection document and **every source contract appearing in either category of the 24-case v1 bundle**, across both categories. This excludes other windows and the other category from those documents as well.

Select four positives and four negatives per category using ascending SHA-256 of `local-cuad-v2-confirmation` plus the unchanged source case identity, with one window per contract/category. Freeze all 16 cases before execution; do not inspect their contents to choose prompts or profiles. Record exclusions, available stratum counts and selection parameters. Test the exclusion boundary with independent constructed archive fixtures. Public data may already be in model training, so call these **previously unused-contract public cases**, not uncontaminated or fresh operational data. Keep the pipeline split as `development` and origin as `actual-exposed`; no operational holdout claim follows.

## Test-first and component coverage

Before implementation, retain failing tests for versioned procedure selection, final-input/reference separation, exclusion of all previously used source documents, deterministic sampling, strict selection parameters and refusal of insufficient strata. Cover the new live adapter's enablement, candidate kind, procedure/schema/verifier binding and journal/grade integration with mocked transport. Retain test source hashes, baseline revision and actual RED/GREEN logs. The test mocks establish software behavior only; the separately frozen real run supplies inference observations.

All 40 planned cases per candidate remain in reporting denominators. Compare the changed procedure with v1 only on the shared development cases; evaluate unused-contract results independently without claiming a controlled latency comparison. Preserve overall RED/AMBER gates and false eligibility. A public quality pass cannot close fresh workload quality, connected scale, business value or learning transfer by itself.
