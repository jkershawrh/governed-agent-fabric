# Existing MaaS proxy comparison results

The existing `granite-3-2-8b-instruct-cpu` endpoint completed all **40 planned model calls** on 2026-10-14, alongside 40 unchanged lexical-baseline decisions. It agreed with **38/40 frozen references**, compared with the previous local Granite 2B profile's 31/40 and the lexical baseline's 39/40. This is a useful stronger-profile comparison, but it does not pass the all-correct criterion or establish production eligibility.

The [protocol](proxy-benchmark-protocol-v1.md), [pre-run freeze](../evidence/proxy-benchmark-v1/pre-run-freeze.json), [manifest](../contracts/proxy-cuad-suite-v1.json), [complete report](../evidence/proxy-benchmark-v1/run/report.json), [journal](../evidence/proxy-benchmark-v1/run/trials.jsonl) and [audited summary](../evidence/proxy-benchmark-v1/summary.json) retain the evidence. One authored transport preflight is counted separately, for **41 total model calls** including preflight. There were no retries, transport failures, reported identity changes or truncated outputs. All 80 planned decisions remain in the denominator.

## Frozen-reference results

- Original 24 cases: 8B **22/24**, versus the previous 2B profile's 19/24 and baseline 24/24. Both categories scored 11/12 and remain RED under the frozen all-correct rule.
- Additional 16 cases: 8B **16/16**, versus 2B 12/16 and baseline 15/16. Each category scored 8/8, a GREEN reference-agreement screen for those cases only. They were already exposed before this proxy experiment and are not a new holdout.
- The 8B endpoint correctly handled the renewal case `CUAD-99e756059c4acaab` that all previous local models and the baseline missed. The two other disagreements are retained. Selecting whichever method matched each known answer would be an oracle, not a demonstrated routing policy.

## Reference problem discovered after the run

Post-run inspection found a material concern in `CUAD-09b2d741e5d3fffd`. The supplied window covers source offsets 0–1800. Its positive reference comes from the short answer “South Dakota” at offset 826, inside the description of where a party was incorporated. The source also contains a full governing-law clause at offset 64901, outside the supplied excerpt. The model returned false for the excerpt. The [source review](../evidence/proxy-benchmark-v1/reference-review-post-run.json) preserves both original annotations and their locations.

This is evidence of a possible mismatch between an answer-location annotation and our clause-presence task. Exact substring alignment alone did not establish semantic reference validity. **Reference integrity is AMBER pending independent adjudication.** The frozen 38/40 score and previous results are unchanged; the suspected label issue cannot be silently corrected after observing answers, counted as a model error without qualification, or used to claim the model passed. The same caveat applies to earlier comparisons using this case.

The other disagreement, `CUAD-004aec2d29807c52`, is a renewal false positive against the frozen reference: the excerpt discusses termination for nonpayment, imbalance notification and ordinary notices. All reference windows need a consistent semantic review before a new confirmation set, including cases where model and baseline agree. Independent references and their translation into the exact task contract are separate requirements.

## Runtime evidence and limits

All responses reported the requested alias and `vllm-0.23.0-417872cc`. The catalog labels this endpoint CPU, but physical hardware, weight digest, quantization, effective context and concurrent server load were not independently verified. This is CPU-labeled endpoint evidence, not CPU hardware qualification. No cluster, model deployment, subscription or API key was created, changed or revoked.

Reported usage was 33,172 prompt tokens and 240 completion tokens across the 40 benchmark calls; maximum prompt length was 1,063 tokens. Model worker time totaled about 85.7 seconds, with a maximum of 3.16 seconds per case; the baseline totaled about 5.74 seconds. Worker time includes client and catalog overhead. These serial observations do not establish capacity, tail latency under load, cost efficiency or causal effects of model size. Model generation, runtime and decoding implementation also differ from the local comparison.

## Engineering and next decision

All **248 local tests pass**, including 10 new proxy checks. Retained [RED](../evidence/proxy-benchmark-v1/tdd-red.json) and [GREEN](../evidence/proxy-benchmark-v1/tdd-green.json) records bind the unchanged test-source hash. The initial RED was missing-module evidence, not proof of a historical defect. EDD freezes the hypothesis and acceptance bar; CDD binds profile/procedure/schema; BDD tests observable enablement, refusal and drift-stop behavior; component checks cover credential handling, transport boundaries, reference separation and journal outcomes.

The optional `litellm-proxy` adapter uses an explicitly configured HTTPS `/v1` endpoint and a runtime-only private credential file. It checks the catalog before each call and stops on reported identity drift. `FOLSOM_PROXY_INFERENCE_ENABLED=1`, `FOLSOM_PROXY_API_BASE` and `FOLSOM_PROXY_KEY_FILE` are required at execution. The key never enters the candidate profile or retained report. The adapter can use a compatible provider without changing the core workload contracts; this experiment does not certify all such providers. Existing cluster-adapter restrictions remain unchanged.

Next: adjudicate reference construction, then freeze independently reviewed, unused cases and compare credible procedures with the strongest baseline. Treat the different strengths as a routing hypothesis to falsify on new cases, not a routing policy derived from known answers. Fresh workload quality, connected scale/recovery, business value and learning transfer remain open. No operational eligibility or execution authority was granted. RHPDS through StarGate remains a later gated stage.
