# GLM 5.3 coding-assistance qualification protocol v1 (declared, not run)

Business purpose: produce the first real capability record for arf! — a
measured qualification of the pinned model `rits/zai-org/glm-5-3` over the
EnMaaS transport for bounded arf! coding-assistance tasks whose acceptance is
executable-test verification — so that model choice for real daily coding work
can become an evidence-ranked decision instead of a fixed configuration.

This protocol is declared before implementation. It binds the qualification
design only. It grants no dispatch authority, connects no arf! approval gate,
runs no model, and qualifies nothing by existing. The consumer side (arf!'s
capability-record import boundary) is already implemented and tested against
offline fixtures; it refuses records with insufficient evidence, wrong scope or
unknown quality, and every refusal retains its reasons. A record produced under
this protocol enters arf! only through that boundary, behind an operator-pinned
binding authored to match this declared scope before any measurement.

## Question

Can GLM 5.3 via the EnMaaS transport complete bounded, arf!-shaped
coding-assistance tasks — small scoped repository changes performed
test-first — at a quality and latency that satisfy the frozen gates below,
such that a `measured-capability-handoff/v0-proposed` record with
`evidence_class: measured_evaluation` can be honestly constructed?

## Scope and transport discipline

- Exactly one model (`rits/zai-org/glm-5-3`) over exactly one transport
  (`https://api.enmaas.devshift.net/v1`). No fallback provider, no retry loop,
  no background inference, no credential persistence — matching arf!'s existing
  EnMaaS transport check, which remains transport-proof only.
- Serial calls at concurrency 1 for v1; a concurrency-2 load point may be added
  only as a separately declared amendment with its own measurements. Load
  points are discrete evidenced points; nothing is interpolated.
- The existing EnMaaS smoke test proves gateway reachability and one fixed
  prompt. It is not part of this qualification and its `task_qualified` result
  stays false until this protocol's gates pass.

## Task and rubric declaration

- Task kind: `bounded-coding` (arf! coding assistance). Rubric revision:
  `glm53-coding/v1`.
- Each case is an arf!-shaped bounded coding task: a pinned repository state,
  a failing test written first, and an acceptance criterion that is the
  project's own executable test suite — deterministic verification, never
  model-graded prose. A case passes only when the new test passes and the full
  prior suite stays green. A case that breaks existing tests, fails to build,
  or requires human repair is a critical failure.
- The case corpus (30 cases spanning pure-function additions, regression-bound
  bug fixes, contract-preserving refactors and schema-validated document
  generation — the arf! self-coding journey shape) is authored and its digests
  frozen into [the contract](../contracts/glm53-coding-qualification-protocol-v1.json)
  before any measurement. This declaration precedes authoring; no case is
  invented at run time, and a changed case list requires a new protocol
  revision.
- Prompts, verifier scripts, case fixtures and the rubric document are
  content-hashed (`prompt_sha256`, `verifier_sha256`, `dataset_sha256`,
  `rubric_sha256`) and repeated in the receipt, per the consumer contract.

## Frozen gates (v1)

- Minimum accepted cases: **27 of 30** (90%).
- Critical failures: **0**. Any broken prior test, unbuildable output or
  human-repaired case fails the run.
- Per-case wall-clock budget: 300 seconds including transport. Cases exceeding
  the budget count as failures in the denominator, never as skipped.
- Latency is recorded per case; a p95 within any deadline is a screening
  condition for future selection, not a per-request guarantee.
- Failed runs are retained in full. A failed run can motivate a protocol
  revision; it never motivates re-running the same frozen cases against the
  same model until green.

## Validity and record construction

- Qualification interval: 7 days from observation. The EnMaaS-served model
  revision can drift without notice; a short interval with deliberate
  re-qualification is honest, a long one is not. `model_revision` binds what
  the gateway reports at run time.
- On a passing run, exactly one record and one receipt are constructed:
  `measured-capability-handoff/v0-proposed`, `evidence_class:
  measured_evaluation`, `status: active`, `authorizes_execution: false`,
  `preference_rank: 0` (single-candidate v1; rank is an ordering hint, not a
  cost), with the load point(s) actually measured and the counts actually
  observed. The receipt repeats every bound field; the record's
  `receipt_sha256` binds the exact receipt bytes.
- arf!'s pinned binding for `coding_change` is authored from this contract's
  scope before the run. The record is then offered through arf!'s import
  boundary, where acceptance or refusal is the consumer's tested behavior —
  including refusal if this scope, evidence or quality fails its checks.

## What this does not establish

No human approval or dispatch authority. No claim about coding quality beyond
the frozen corpus. No multi-model comparison — the value question (does
evidence-ranked selection beat the owner's fixed choice on real daily work)
requires its own declared evaluation after this qualification exists. No
tail-latency, concurrency, failover or cost claim. No authority transfer to
TCA or any runtime. A passing run makes one record current for seven days;
it qualifies nothing else.

## Prerequisites and order

1. Author and freeze the 30-case corpus with digests (contract v1 stays
   `declared_not_run` until then; authoring bumps the contract to `frozen`).
2. Author arf!'s pinned binding for `coding_change` from this scope.
3. Run once, serially, retaining every outcome.
4. Construct the record + receipt; offer them to arf!'s import boundary.
5. Retain the run report here as `glm53-coding-qualification-results-v1.md`.
