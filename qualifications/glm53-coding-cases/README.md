# GLM 5.3 coding-qualification case corpus (authoring)

Case corpus for the [qualification protocol](../../docs/glm53-coding-qualification-protocol-v1.md)
and its [frozen contract](../../contracts/glm53-coding-qualification-protocol-v1.json).
Status: **frozen (v3) — 30 of 30 cases across all four task-mix categories,
RED-verified at baseline before any measurement. The v3 re-freeze corrects
three schema-case judges that crashed on valid documents (see the v2 results
doc); v4 run passed 30/30 with zero critical failures; the record was accepted through arf!'s import boundary (see docs/glm53-coding-qualification-results-v4.md).**

## Case format

Each case directory contains:

- `case.json` — the declaration: category, rubric binding, acceptance rule,
  budget, critical-failure conditions, digests of every workspace file, the
  exact prompt and the exact verifier, plus the recorded baseline.
- `prompt.md` — the exact prompt text sent to the model (`prompt_sha256`).
- `verifier.sh` — the exact acceptance command (`verifier_sha256`), run from
  the workspace directory.
- `workspace/` — the pinned initial repository state, including the
  failing-first test. File digests are frozen in `case.json`.

## Authoring rules

1. **Failing-first, always.** Every case is RED at baseline — including
   refactors, which carry a structural test that fails while the duplication
   exists. The baseline suite result is recorded in `case.json` and enforced
   by `tests/test_glm53_coding_cases.py`.
2. **The model implements; the tests never change.** A case whose tests are
   modified during a run is a critical failure.
3. **Acceptance is executable.** A case passes only when the full suite is
   green — the new test passes and every prior test stays green. No
   model-graded prose.
4. **Digests freeze at corpus completion.** The manifest records a digest per
   case; changing any case after freeze requires a new protocol revision.

## Remaining authoring

26 more cases across the four categories, weighted toward the shapes the arf!
self-coding journey actually exercised (small scoped changes, regression-bound
fixes, contract-preserving refactors, schema-validated documents). When the
corpus reaches 30, the contract's `case_corpus.status` moves to `frozen` and
the digests become binding for measurement.
