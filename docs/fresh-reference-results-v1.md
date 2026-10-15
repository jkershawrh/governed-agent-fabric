# Previously unused public reference preparation

The [frozen preparation protocol](fresh-reference-protocol-v1.md) produced **80 cases across 75 previously unused source contracts**. The qualification cohort contains 40 cases from 38 contracts; confirmation contains 40 from 37 other contracts. Each cohort has ten annotation-positive and ten annotation-negative samples per category. Those sampling strata remain provisional until semantic review.

All 102 original-test contracts were excluded, including the 35 used in prior experiments. Every selected excerpt and original annotation reproduces the pinned full source. There is zero source overlap between cohorts or with earlier cases, and zero identical input or excerpt-text overlap across those boundaries. Exact comparisons do not establish absence of near duplicates or prior model-training exposure. These are public cases outside the dataset's published test split, not an uncontaminated model holdout or new customer data.

**Reference integrity remains AMBER for every case.** There were zero model or reviewer calls, no baseline scoring, no changed historical labels and no case replacement. The cohort names describe intended later use, not successful qualification or confirmation. Structural alignment is GREEN for this preparation only.

## Why the source pool changed

The retained metadata-only [inventory](../evidence/fresh-reference-v1/feasibility-inventory.json) found only one unused renewal-notice-positive source remaining under the existing window rule in the original test split. The rest of the pinned full corpus contains 408 sources, including 81 with eligible renewal-positive windows. This was known before freezing the new selection. The new protocol excludes the entire original test split and fixes its seed, balance and source-separation rule before selecting excerpts. It does not quietly reuse exposed cases or shrink the sample after observing model results.

## Review and execution prerequisites

The combined [80-case review packet](../evidence/fresh-reference-v1/prepared/review-packet.json) contains exact candidate-visible text, definitions and input bindings. Expected labels, annotation spans, cohort membership, source-audit flags and candidate outputs are absent. Reviewer instructions require every positive, negative and unresolved case to receive an evidence-backed decision. Source IDs remain linkable, so reviewer independence still depends on the actual review process.

Independent review of this packet and the earlier 40-case packet remains pending. This session requires explicit user authorization before spawning a reviewer agent; no delegation has occurred. A model-based review, if authorized, will be described as such and will not be presented as human legal validation. Disputed or unresolved cases block confirmation and stay in the denominator. Any reviewed reference contract must be versioned separately from the legacy annotation-agreement verifier.

Qwen's deployment and endpoint identity checks remain separate. Before a candidate sees confirmation inputs, freeze independently reviewed references, the exact procedure/profile/runtime, fixed and lexical comparators, routing policy, resource/deadline boundaries and numerical benefit/risk criteria. This preparation is not a complete live-evaluation freeze. No product gate or execution permission is promoted.

## Engineering evidence

Eight new component tests pass and the complete suite passes **268 tests**. The [retained evidence](../evidence/fresh-reference-v1/README.md) includes the initial missing-module RED, an intermediate failure for malformed annotations in an excluded document, the corrected GREEN run and the unchanged initial test/protocol hashes. The fix validates source annotations before skipping excluded documents. The intermediate failure log was retained without a separate source snapshot; the final tested implementation is bound by the pre-preparation freeze and full-test record.

Tests cover source isolation, full denominators, determinism, label-blind packaging, malformed/duplicate source refusal, insufficient strata, partial-window accounting and parsing the exact verified bytes even if the archive path is replaced. No serving adapter, consumer integration or new product architecture was added.

A subsequent [legacy-reader repair](../evidence/legacy-preparation-bytes-v1/README.md) applies the same verified-byte rule to the older sampling utility. The controlled replacement regression failed before the fix and passed afterward; the complete suite now has 269 tests. Reproduction under the new source preserves all 120 old/new cases and this 80-case review packet exactly. The original preparation freeze remains unchanged and is reproducible at commit `e6d249597e2abf5e5d351246566e4126c957c65c`.

The excerpts and provisional annotation-derived strata are adapted from The Atticus Project and Hendrycks, Burns, Chen and Ball, *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review* (2021), under CC BY 4.0. [Pinned source and license provenance](local-benchmark-protocol-v1.md#public-reference-data-and-selection) are unchanged. The adaptations here are fixed windows, provisional binary strata, source-separated cohorts and review packaging.
