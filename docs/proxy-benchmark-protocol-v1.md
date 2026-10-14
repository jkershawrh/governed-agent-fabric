# Existing MaaS proxy comparison v1

Declared after one authored transport preflight and before benchmark calls. The user requested stronger RACMaaS models through the existing LiteLLM proxy, emphasizing CPU inference. The supplied existing credential's catalog includes `granite-3-2-8b-instruct-cpu`. No key, subscription, deployment or serving configuration is created or changed.

## Hypothesis and frozen comparison

Hypothesis: the existing 8B endpoint can satisfy the same all-correct clause-category criterion that the local 0.5–2B candidates failed. Use the exact 24 v1 and 16 v2 CUAD cases, category definitions, four authored examples, boolean schema and independent reference verifier from the [v2 procedure](local-benchmark-protocol-v2.md). These 40 cases are now exposed development data. This comparison adds no fresh operational or uncontaminated holdout claim.

Freeze one serial pass of **40 model calls and 40 unchanged lexical-baseline decisions** before running. Preserve the two sample cohorts and both categories separately. Every planned case remains in the denominator. Require all correct, schema-valid answers, matching reported model/runtime identity, no truncation and completion within the 40-second worker budget. Wrong answers are RED; mechanical failures are retained. Stop on a reported identity change. No retries, fallback, prompt repair, label edits or post-result threshold changes. A model pass would qualify only these cases and conditions; matching the baseline does not establish added value.

The already completed preflight used an authored, single-sentence governing-law example outside the benchmark. It returned HTTP 200, the exact requested alias and `system_fingerprint=vllm-0.23.0-417872cc` with a valid boolean. Count it separately from the 40 benchmark calls. Freeze these observed identity strings in the profile. Reported metadata are not weight digests, independent attestation, proof of physical CPU use or a guarantee of routing to an immutable backend.

## Transport contract

The optional `litellm-proxy` adapter requires procedure `public-cuad-fewshot-proxy-v1`, the unchanged public relevance verifier/schema, a live-model candidate, explicit runtime enablement, and an HTTPS `/v1` base matching runtime configuration. Credentials are runtime-only, read from an owner-private regular file, never serialized into a profile, request journal or report. Disable redirects and proxies; use normal certificate verification. Permit only model-catalog GET and chat-completions POST, bounded response size and request time. Reject URL credentials, query strings, fragments and other paths. Do not add access or alter any previous adapter's namespace/key rules.

Send temperature 0, seed 0, output cap 64, one non-streaming response and the equivalent JSON-schema response format verified by preflight. HTTP timeout is 30 seconds; worker budget is 40 seconds. The proxy controls server context and scheduling; local Ollama's `num_ctx` is not a portable request field and must not be represented as an enforced proxy setting. The visible catalog lists 4,000 context tokens for this alias; independently verified effective context, weights, quantization, hardware and load remain unknown.

Before each call, confirm that the exact requested model still appears in the credential's catalog. Afterward, check one completed response, exact reported alias and frozen fingerprint, and retain actual token usage and elapsed time. A changed fingerprint or alias stops subsequent attempts with a partial journal and explicit unrun count. Missing/invalid response fields fail the trial; no output is silently corrected. All eligibility/authority flags stay false and existing unmeasured gates stay AMBER.

## Engineering and interpretation

Retain actual test-first RED/GREEN evidence for URL/credential boundaries, strict profiles, reference separation, drift and truncation handling, explicit enablement and pipeline journaling. Mocked software tests are separate from model-quality evidence. The proxy adapter is optional; neither repository's core depends on RACMaaS or LiteLLM.

Report all 80 decisions, mistakes, observed token usage, identities and limitations. Compare quality on shared cases with previous results, without attributing every difference to parameter count: model generation, serving runtime and decoding implementation also differ. Serial timings do not establish CPU/GPU economics, scale, business benefit or learning transfer. RHPDS production-data evaluation remains a later gated stage.
