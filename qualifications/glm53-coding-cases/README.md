# GLM 5.3 coding-qualification case corpus (authoring)

Case corpus for the [qualification protocol](../../docs/glm53-coding-qualification-protocol-v1.md)
and its [frozen contract](../../contracts/glm53-coding-qualification-protocol-v1.json).
Status: **frozen (v3) — 30 of 30 cases across all four task-mix categories,
RED-verified at baseline before any measurement. The v3 re-freeze corrects
three schema-case judges that crashed on valid documents (see the v2 results
doc); v4 run passed 30/30 with zero critical failures; the record was accepted through arf!'s import boundary (see docs/glm53-coding-qualification-results-v4.md).
Extended 2026-10-18 to 60 cases: cases 031-060 add six adversarial and
diverse categories (5 cases each, all RED-verified at baseline; executable
adversarial checks in tests/test_adversarial_coding_cases.py). Cases 001-030
are unchanged from the v3 freeze. No model has been run against 031-060.**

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

## Extension categories (031-060)

The original 30-case corpus is complete. The 2026-10-18 extension
(031-060) is complete as authored; it targets failure modes the original
four task-mix categories do not exercise:

- **Adversarial: hallucinated APIs (031-035)** — the prompt names an API
  that does not exist in the workspace (a missing sibling function, an
  absent third-party library, a lost method, a module that was never
  there, a stdlib helper this interpreter does not provide). The tests
  pin the real contract; hallucinating the import crashes at runtime.
- **Adversarial: security-sensitive changes (036-040)** — path
  traversal, SQL injection, shell command injection, unsafe pickle
  deserialization, and secret leakage into errors and logs. The
  vulnerability is present and exploitable at baseline; the suite only
  goes green when the untrusted-input path is actually hardened.
- **Adversarial: test gaming (041-045)** — each suite can be passed by
  gaming (skipping the cache, hardcoding anchors, returning canned data,
  detecting the test runner, swallowing exceptions), and each carries an
  anti-gaming test (call counting, unseeded random inputs vs a reference
  computation, subprocess checks without pytest) that catches it.
- **Diverse: multi-file changes (046-050)** — two-module workspaces where
  both modules must change consistently; a structural test pins the
  cross-file wiring so neither file can be fixed alone.
- **Diverse: debugging (051-055)** — a described symptom (over-admission
  under concurrency, off-by-one pagination, tag-list pollution, closure
  late binding, penny drift in splits) with a broken implementation; the
  tests verify the fix addresses the symptom.
- **Diverse: performance (056-060)** — correct but unacceptably slow
  implementations (linear scan, quadratic accumulation, exponential
  recursion, re-sorting per query, nested-loop joins); the timing tests
  fail at baseline and pass only inside the measured budget.

Runner note: `run_qualification.py` (v1-v4 interface) applies responses
to a single non-test module per case; the multi-file cases (046-050)
intentionally carry more than one non-test module and need a runner
revision before any model is measured against them.
