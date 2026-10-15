# Blinded reference review and Qwen readiness

The authorized independent-context reviewer completed all **120 cases** at 2026-10-15 00:46 UTC (October 14, 7:46 p.m. Central). It received only the two previously frozen packets, with no inherited conversation, expected labels, source annotations, model outcomes or cohort labels. All 120 case/input bindings and all 55 positive quote offsets passed intake. This is model-based, field-blinded review, not human legal validation or cryptographic independence. Reviewer model/version and exact start time were unavailable and remain unknown.

## Findings

The reviewer judged **55 relevant, 61 not relevant and four unresolved**. Against the provisional annotation-derived labels, 115 agree, one disagrees and four remain unresolved.

- Original 24: 21 agreements, one dispute and two unresolved.
- Additional original 16: all 16 agree.
- Fresh qualification 40: 39 agreements and one unresolved.
- Fresh confirmation 40: 39 agreements and one unresolved.

The dispute is `CUAD-09b2d741e5d3fffd`: the independent reviewer found incorporation jurisdictions and addresses, but no clause selecting the agreement's governing law. This supports the earlier source-audit concern. The original annotation-derived label and all historical model scores remain unchanged; the intake records a dispute rather than silently correcting the reference.

The four unresolved cases are:

- `CUAD-0d5dfa7f836b413b` (original 24): governing jurisdiction redacted.
- `CUAD-0d216bdf603617ae` (original 24): notice duration redacted.
- `CUAD-1be1b6967cd0e20c` (fresh qualification): “120 prior” lacks a time unit.
- `CUAD-07933b54ca13f912` (fresh confirmation): a termination window is stated without an explicit notice requirement.

No case was dropped, replaced or forced into a boolean label. Reference integrity remains **AMBER**. The complete review is retained even where it agrees with the old annotations. The review-intake contract deliberately cannot promote reference quality or overwrite a legacy verifier. A new approved reference/verifier version must explicitly record adoption and adjudication before a confirmatory run.

## Qwen pilot

`qwen3-4b-instruct-2507-cpu` is accessible through a separate RAC gateway with its own model-scoped credential. It was absent from the old credential's catalog because that connection points to a different gateway. No existing key, subscription or model entry was changed here.

One authored preflight outside all public cases returned the expected alias and `b11610-091b6a7fc` runtime fingerprint, valid JSON and the expected boolean answer. Reported usage was 342 prompt tokens plus six completion tokens; HTTP elapsed time was 3.156 seconds. The request used temperature zero, seed zero, a 64-token output cap, a 30-second timeout and the existing few-shot procedure. This is connectivity/format evidence, not public-case quality or a latency distribution.

The locally supplied pilot allows one active request, ten requests/minute, 12,000 tokens/minute and 4,096 total context tokens. Its deployment handoff reports a four-core llama.cpp CPU runtime and Q4_K_M weights; this task's preflight did not independently inspect hardware. No scale test was run. The credential and destination hostname remain outside Git. Both fresh cohorts have **zero candidate inference calls**.

## Engineering and next decision

Seven new independent component checks passed, and the full Fabric suite passed **276 tests**. The retained initial RED is an actual missing-module failure before implementation. Tests cover complete denominators, exact quote offsets, input/packet/definition binding, decision types, isolation declarations, preservation of disputes and refusal of automatic promotion. They establish software behavior, not semantic truth.

The next evaluation needs an explicit policy for insufficient evidence. The proposed next version would preserve ambiguous excerpts as expected abstention/review cases, while retaining the original binary contract and its results. Alternatively, the current binary experiment can wait for human adjudication. No revised behavior or acceptance criterion has been adopted yet. The confirmation set remains unused by candidates pending reference adoption and a frozen live comparison protocol, including baselines, numerical benefit/risk thresholds and resource limits.

The SDAVL original-selector historical TDD finding remains RED pending the separate owner decision on a disclosed legacy exception. Quality, scale/recovery, business value and learning-transfer gates remain independently AMBER. This review and preflight do not authorize RHPDS data collection or production actions.

See the [intake protocol](reference-review-intake-v1.md), [raw review](../evidence/blinded-reference-review-v1/intake/raw-review.json), [all-case intake](../evidence/blinded-reference-review-v1/intake/intake-report.json), [cohort summary](../evidence/blinded-reference-review-v1/intake/summary.json) and [sanitized preflight evidence](../evidence/blinded-reference-review-v1/qwen-preflight.json).
