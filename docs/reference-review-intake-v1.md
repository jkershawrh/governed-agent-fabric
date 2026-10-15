# Blinded reference-review intake v1

Declared before importing the independent review or making new public-case inference requests.

## Purpose and scope

The user authorized a separate blinded reviewer for all 120 prepared public cases: 40 previously exposed cases and two previously unused 40-case cohorts. The reviewer receives only the two previously frozen label-blind packets, in a fresh context with no inherited conversation, labels, model outcomes, source annotations or cohort identities. This is model-based review with field blinding; it is not human legal validation, cryptographic independence or proof of uncontaminated training data.

Hypothesis: every submitted decision can be matched to exactly one frozen input, and every positive supporting quote can be reproduced at its declared offsets. A missing/duplicate/extra case, changed packet/input/definition, invalid boolean, conflicting status or nonexistent quote fails intake. All cases remain in the denominator. A valid unresolved judgment remains AMBER. A disagreement with the provisional annotation label remains disputed pending explicit, separately recorded adjudication; it must not silently overwrite that label.

## Contract and behavior

`fabric.public-reference-review/v1` is a normalized submission containing the original submission SHA-256, declared reviewer provenance, UTC completion time, canonical packet digests and all decision rows. Normalization copies decisions, quotes, offsets and rationales verbatim. Retain the raw submission unchanged. Provenance records an independent context and declared absence of prior labels/results; hashes and declarations cannot authenticate reviewer independence.

`fabric.public-reference-intake/v1` records every case, its original annotation-derived label, submitted label, exact input digest, decision and disposition. It is a review-intake contract, **not an approved reference verifier**. Every resulting `reference_integrity` remains AMBER until disputes/unknowns and the reference adoption decision are explicitly settled under a new reference/verifier version. The legacy verifier remains unchanged. No live or production qualification follows from reviewer agreement.

Given complete input-bound review rows, when intake runs, it preserves every original reference and every reviewer decision. Given a positive judgment, it requires a nonempty exact quote with integer Unicode-character offsets relative to the supplied excerpt. Given a negative judgment, it requires a specific rationale. Given an unresolved judgment, it retains a null label, unresolved status and rationale. Given a label disagreement, it records a dispute; it does not regrade historical predictions. Given malformed or incomplete review evidence, it refuses the intake as a whole. No case replacement, selective review or denominator reduction is allowed.

Use the same checks on each whole cohort for reporting after the complete 120-case input has passed validation. Cohort reporting is an attribution of the all-case review, not a new selection or review round. The untouched confirmation set cannot be sent to candidates until reference adoption and a complete live comparison protocol are frozen.

## Independent component checks and evidence

Add tests before implementing intake: complete review with no mutation; exact positive quotes and Unicode offsets; missing/duplicate/extra cases; packet/input/definition tampering despite recomputed hashes; type/status/rationale failures; unresolved/disputed cases retained with no promotion; and reviewer provenance boundary checks. Retain the actual initial failure, test-source hash and baseline revision, followed by component and full-suite GREEN. Synthetic component checks do not establish semantic correctness.

## Qwen readiness

The separately deployed Qwen3 pilot uses the RAC gateway and its own existing model-scoped credential. A single authored preflight outside all 120 cases completed with the expected alias/fingerprint and valid JSON. Keep the credential runtime-only. The pilot allows one active request, ten requests/minute, 12,000 tokens/minute and 4,096 total context tokens; no concurrency/scale experiment is authorized by this preflight. Public-case comparison remains a later, separately frozen experiment. The original gateway and key remain unchanged.
