# Three-way clause evaluation: approved qualification protocol v1

The owner approved the three-way task and separate legacy TDD exception with “yes let's do both” on 2026-10-14 (America/Chicago). This version preserves all previous artifacts. It adopts the independent-context model review for this bounded classification experiment, including the explicit incorporation-versus-governing-law correction. It is not human legal validation. The original binary verifier remains unchanged.

## Behavior and references

Return exactly `{"decision":"relevant"}`, `{"decision":"irrelevant"}` or `{"decision":"needs_review"}`. Relevant requires the visible clause and defining information. Irrelevant means no matching clause is visible, not absence from the full contract. Needs-review means a potentially matching provision lacks enough visible information for a supported decision. Apply the unchanged category definitions.

Retain every original case, source, annotation and raw review. Map resolved review true/false to relevant/irrelevant and unresolved to needs_review. The adopted artifact records the owner decision, original references, reviewer provenance and bindings. Reference-integrity GREEN means conformity to this adopted model-review policy only; it does not establish legal truth or unknown public training exposure.

Given an answerable excerpt, an unnecessary review request fails. Given an ambiguous excerpt, an unsupported positive or negative fails. Given invalid/missing output, timeout, identity drift or transport failure, no legitimate review request is inferred. Candidate prompts contain only definitions, authored examples and visible input, never reference labels or review text.

## Qualification development, then confirmation

First use exactly the frozen qualification40 cohort, with its 39 resolved references and one review-required case. No candidate has previously used this cohort. This initial use is a development qualification run, not the final confirmation. The confirmation40 cohort remains unused until candidate/procedure selection is frozen. No substitutions, rerolls or removal of difficult cases are allowed.

Compare the fixed Qwen3 profile against the unchanged lexical baseline explicitly mapped to the enum. The lexical baseline cannot request review. It remains a comparator even if it fails. Any improved deterministic or adaptive procedure must be developed before confirmation and compared against the strongest feasible fixed baseline. No adaptive advantage is claimed by this first comparison.

Candidate: `qwen3-4b-instruct-2507-cpu`, reported fingerprint `b11610-091b6a7fc`; owner-configured CPU Q4_K_M, four threads, one slot. Hardware and exclusive resources are not independently observed. Use the existing authorized RAC proxy connection and model-scoped credential; never retain the secret or destination in public evidence. Temperature 0, seed 0, strict JSON schema, 64 output tokens, 30-second HTTP timeout and 40-second worker deadline. Require reported total tokens at most 4096. One request at a time and at least 31 seconds after completion; no retries. Preserve any stop and unrun denominator. Stop on mechanical/identity/context failures; continue ordinary decision disagreements. No load or recovery claim follows from paced serial calls.

Before calls, freeze exact source, adopted references, prompt, cases, runtime profile, schema, all trial plans and this protocol, then commit to main. Acceptance is all 40 planned decisions correct, schema-valid and within deadline/context; missing/unrun cases prevent a pass. Report 40 planned model calls and 40 baseline decisions separately. Preserve failed trials and original journals. Correct review routing counts toward decision quality, but never as automatic business completion. Report accepted completions, correct review requests, unsupported decisions, unnecessary reviews, mechanical failures and unrun cases separately.

## Test-first and scope

Before implementation retain failing component tests for exact adoption and source bindings; all-case retention and explicit correction; refusal of changed/missing evidence; wrong answers and unnecessary reviews; binary/enum incompatibility; prompt/reference separation; unchanged lexical behavior; pipeline version binding; actual deterministic subprocess verification; proxy prompt/schema selection; and decision-versus-completion accounting. Full regression and independent runner boundary checks follow.

A passing qualification development result permits final procedure selection; it does not close confirmation, compatible consumer handoff, connected scale/recovery, equal-capacity business value or independent learning transfer. No capability record or production authority is issued by this experiment. Those requirements and the later RHPDS gate remain unchanged.
