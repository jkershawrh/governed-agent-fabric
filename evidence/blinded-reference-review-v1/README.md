# Blinded reference review v1

Authorized separate reviewer, `fork_turns=none`, given only the two previously frozen review packets. No prior outcomes, reference labels or known disputed case IDs were included in its assignment. The reviewer declared it accessed only permitted fields. These are local orchestration observations and reviewer declarations, not authenticated identity or proof of independence.

The exact raw submission is preserved at `intake/raw-review.json`, SHA-256 `475784d266ee73a6da35a8f0648ccbedd12c9666791bf7cf6184781f3affd457`. Normalization copied every case decision, quote, offset and rationale unchanged. Intake verified raw packet byte hashes, canonical digests, input definitions and all 120 unique cases. All 55 positive quotes match. No source annotation or historical score changed.

`intake/summary.json` reports cohort attribution after the whole 120-case review passed intake. Its candidate-call counts refer to this review step, not the historical calls on the original 40. The raw review records 55 positives, 61 negatives and four unresolved; comparison with the provisional labels gives 115 agreements, one dispute and four unresolved. Reference integrity is AMBER, with no adopted reference or authorized execution.

Reproduce into a new directory from the repository root:

```sh
python -m scripts.intake_blinded_review_v1 --submission evidence/blinded-reference-review-v1/intake/raw-review.json --output-dir work/review-intake-reproduction
```

The reproduction script pins the raw submission and verifies both input packets and all four original case bundles. This is intentionally a fixed experiment reproducer, not a general reviewer identity service.

`tdd-red.*` preserves the actual missing-module failure, baseline revision and test/protocol hashes before implementation. `component-green.*` records seven passing component checks; `full-green.*` records 276 passing tests. `qwen-preflight.json` contains a single authored transport call, with destination hostname omitted and no credential. No public-case inference was run.

See [results and remaining decisions](../../docs/blinded-reference-review-results-v1.md).
