# Previously unused public reference cohorts v1

This protocol is declared before selecting or inspecting the new excerpts. The feasibility inventory inspected only source identities and annotation-stratum counts, not excerpt contents or candidate outputs. It found only one unused renewal-notice-positive source in the original test split, versus 81 eligible sources outside that split. The inventory is retained with this experiment.

## Purpose and hypothesis

Prepare trustworthy inputs for a bounded public clause-classification experiment before running another model comparison. The immediate falsifiable hypothesis is mechanical: two 40-case cohorts can be selected reproducibly, outside all prior test contracts, with no source overlap between cohorts, exact source/annotation bindings and no expected labels or results in the review packet. A broken binding, duplicate identity, source leakage, insufficient stratum or changed archive fails preparation. It does not justify shrinking the sample or changing the seed.

Semantic reference integrity remains AMBER until independent task-specific review is completed. This preparation does not establish fresh workload quality, model superiority, live scale, business value, learning transfer or production eligibility.

## Source and fixed selection

Use the existing official CUAD v1 archive, SHA-256 `f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a`, and its `CUADv1.json` member. Parse the exact bytes whose archive hash was verified. Exclude **all 102 source documents in `test.json`**, which includes every source used in the earlier 24-case and 16-case bundles and the format-inspection source. Also explicitly union all source identities from those two digest-checked historical bundles. Refuse ambiguous source identities or a test document absent from the full source.

The remaining pool contains 408 contracts. These come from outside the dataset's published test split; they are not an uncontaminated holdout or new operational data. Public data and annotations may be in model training. Keep `origin=actual-exposed` and development scope. Dataset attribution, official upstream provenance and CC BY 4.0 terms remain in the [original protocol](local-benchmark-protocol-v1.md).

Use the unchanged two task definitions and consecutive 1,800-character windows. Preserve the earlier full-annotation/partial-overlap rule **only as an annotation sampling stratum**, not semantic truth. Reject malformed source annotation groups; exclude windows with partial annotation overlap. Do not filter short annotations, difficult cases, suspicious references or model disagreements.

Select two cohorts in this order: `qualification`, then `confirmation`. Each contains ten annotation-positive and ten annotation-negative windows per category, for 40 cases per cohort and 80 total. Within each cohort, allow at most one window per source/category. For each category, select positive then negative strata using ascending SHA-256 of `public-review-cohorts-v1:<cohort>:` plus the original source case identity (`document:paragraph:category:start`). Sort ties by full source identity. Exclude every source selected for qualification from every confirmation category. Stop without a prepared output if any declared stratum cannot be filled. Do not reroll seeds or replace cases after review.

Record per-stratum eligible window/document counts, all exclusions, document counts, source member hashes, candidate case hashes and source-audit rows. The structural audit must reproduce excerpt bytes, original annotations and the provisional derivation for all 80 cases. Bind the full-member name and hash in each provisional reference's provenance. Freeze source, protocol and tests before preparation; retain exact results afterward.

## Independent review before candidate inference

Combine all 80 cases into one packet using `reference_audit.review_packet` and ordering seed `public-review-cohorts-v1:blind-order`. Include only case ID, category, definition, excerpt and input digest. Omit cohort labels, provisional labels, source annotations, audit flags and candidate outputs. Case IDs remain linkable to files, so this is field-blinded review packaging, not authenticated or double-blind reviewer independence.

Every case needs a relevant/irrelevant/unresolved decision with an exact supporting quote or a specific absence/ambiguity rationale. Review only the supplied excerpt against the category definition. Do not infer governing law from an incorporation address or a renewal-notice period from an unrelated termination provision. Do not use full-contract context unavailable to the candidate. Review agreement cases and negatives as well as suspected errors. Record reviewer identity/method, time, input binding and any access to prior labels/results. Disputes require explicit adjudication and remain visible; unresolved cases block the confirmatory evaluation rather than silently leaving its denominator. Model-based review must be labeled as such and is not human legal validation.

The independent reviewer decision remains pending. This agent has inspected earlier outcomes and will not label its own review as independent. Preparation is authorized work; spawning a reviewer agent still requires the pending user authorization under this session's delegation rule. No candidate or reviewer inference is included in this protocol.

Reviewed references, if available, must use a new explicit verifier/reference contract. Preserve provisional references and all historical scores, including known RED outcomes. Do not turn the legacy verifier GREEN by setting a review flag. Case corrections are versioned and frozen before candidate access.

## Subsequent evaluation boundary

The qualification cohort is intended for developing and measuring compatible procedures. Confirmation remains unused by candidates until references, procedures, model/runtime identities, baselines, all-case metrics, deadlines, resource boundaries, routing policy and numerical benefit/risk thresholds are frozen. The unchanged lexical baseline must be retained alongside every fixed model; choose the strongest feasible fixed comparator rather than a convenient weaker one. The existing all-correct public quality criterion is not weakened by this preparation.

Qwen is still deploying according to the user. Availability, exact alias, runtime identity and physical CPU evidence are separate checks; a CPU name or a successful catalog read does not establish them. There are zero planned inference attempts here. This document is a reference-preparation freeze, **not a complete live experiment authorization or runtime freeze**. Unset live-business criteria remain AMBER.

## TDD, CDD, BDD and CBT checks

Before implementation, retain failing tests for exact verified-byte parsing despite path replacement, exclusion of all test/history sources, disjoint cohorts with complete 40/40 denominators, deterministic selection, preserved partial-window exclusions, strict parameter/source contracts, refusal of insufficient strata and blind-packet field boundaries. Synthetic small archives test these mechanics without exposing the public candidates. Retain the initial missing-module failure as implementation absence, then the passing component and full-suite outputs. No new service or product architecture is introduced; this is a reproducible dataset-preparation utility.
