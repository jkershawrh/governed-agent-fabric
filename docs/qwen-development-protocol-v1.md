# Qwen3 development comparison v1

This experiment is declared before any Qwen3 request on the 40 original public excerpts. The previously completed single authored preflight is separate. The new 80-case review cohorts remain untouched by candidates. This development comparison does not resolve the pending ambiguity policy, adopt references, close a production gate or replace the original notice-day extraction workload.

## Hypothesis and fixed procedure

The new Qwen3 pilot may be a useful candidate for a later fresh experiment if it completes all 40 requests within the unchanged mechanical budget and agrees with all 38 resolved independent-review judgments. Any mechanical failure or disagreement falsifies that bounded development hypothesis. The other two cases remain unresolved and prevent an all-case semantic quality pass. Review agreement is diagnostic evidence, not an adopted verifier or proof of truth.

Use every original case, in the unchanged v1 24-case order followed by the v2 16-case order. Preserve categories, excerpt bytes, provisional annotation labels, the original boolean schema, four authored examples and fewshot-v2 messages. The model never receives reference annotations, review decisions, disagreement flags, prior candidate outputs or cohort metadata. Compare Qwen3 with the unchanged lexical baseline on every case. Both baseline and candidate retain all 40 planned decisions. Keep the existing all-correct annotation-agreement criterion and all historical scores unchanged, including the disputed incorporation-versus-governing-law label.

Declare one pass, **40 model requests and 40 baseline decisions**, no automatic retries, fallbacks, prompt repair, case substitution, label edits or threshold changes. Incorrect but completed answers continue so the full error distribution is observed. Any adapter failure, timeout, schema failure, changed identity or uncertain response stops further model requests; retain recorded trials plus the complete planned and unrun denominators. A failed run is never silently resumed or restarted.

## Identity and resource boundary

Use the existing separate RAC pilot connection with exact alias `qwen3-4b-instruct-2507-cpu` and fingerprint `b11610-091b6a7fc`. Freeze the runtime profile digest and destination hash before execution; keep endpoint hostname, credential path and key outside Git. The existing proxy adapter verifies catalog presence before each call and exact response identity afterward. The key is reused within its authorized pilot scope; no subscription, registry, deployment or key changes occur.

Use temperature zero, seed zero, strict boolean JSON schema, non-streaming output capped at 64 tokens, HTTP timeout 30 seconds and worker deadline 40 seconds. The owner-supplied pilot configuration reports a 4,096-token total context limit; this client does not change the server's context setting. Retain reported usage and refuse to claim cost/hardware measurements from aliases alone.

Execute only one case at a time. Wait at least **31 seconds after completion** before starting another case. This conservative pace permits at most two successful model completions per rolling minute. At the reported 4,096-token context ceiling that is at most 8,192 reported tokens, below the supplied 12,000-token/minute limit. Each case makes one model-catalog GET and one chat POST, remaining below the ten-request/minute key limit even when discovery counts. Stop on any request failure instead of probing quotas or retrying an uncertain in-flight call. No concurrent or scale test is included. These imposed gaps are experiment pacing, not measured endpoint latency or a service-capacity claim.

## Reporting and interpretation

Freeze every single-case baseline/model plan before the first request, using the existing workload pipeline. Retain its source hashes and each original report locally. Commit sanitized trial rows, aggregate counts, input and source digests and diagnostic review agreement; do not commit destination-bearing frozen bundles or credentials. Report categories and original24/additional16 separately. Preserve every outcome, reported token count and worker/HTTP time. Aggregate time statistics are descriptive serial observations, not load or business-value qualification.

For each candidate report original annotation agreement over all 40 planned cases; resolved-review agreement, resolved-review disagreement, two unresolved references, mechanical failures and unrun cases over the same full denominator. Never report 38 reviewed cases as a complete 40-case pass. Do not reinterpret old candidate scores using new reference decisions. Reference integrity and product qualification remain AMBER; operational eligibility remains false.

## Engineering discipline

The core proxy adapter, prompts, baseline and verifier are unchanged. The experiment wrapper freezes exactly two comparators per case, enforces pacing and refuses restarts into an existing output directory. Retain initial test-first RED before implementation and GREEN checks for full paired plans, source/plan binding, duplicate cases, completion-based pacing, continued quality-failure collection, mechanical-stop behavior and retained partial journals without retry. Full regression tests must pass before requests begin. This wrapper is an optional development experiment, not a new product dependency or exporter.
