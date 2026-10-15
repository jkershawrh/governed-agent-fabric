# Renewal decision policy v8: paired development experiment

Declared October 15, 2026, before implementation or model access. Base: `ee395d9ce2b19c6683933c08d15755c3c5b2fbe1`. The active owner goal is to push the complete project gates to GREEN. This experiment addresses the remaining raw-model error; it does not redefine product success as a development pass.

## Hypothesis and intervention

An explicit distinction between ordinary termination, periodic renewal/continuation and ambiguous notice timing will correct the known generic-termination error without losing supported renewal decisions or the useful ambiguity review. Change only the notice-category prompt policy and its authored examples. Keep the v7 checker unchanged in both arms, and leave governing-law messages byte-identical to the existing prompt. Do not add a deterministic rule that converts failed positive matching into an irrelevant answer.

The control is the existing evidence prompt with the v7 checker; treatment is the revised prompt with the same checker, CPU model, runtime, budgets and inputs. Also record the existing lexical baseline, every raw decision and every final decision. This isolates prompt effects from verifier changes. There is no training or memory promotion.

## Cases and fixed acceptance

Before inference, freeze twelve authored contrast cases and two consumed v2 cases: the remaining generic-termination error and the correctly reviewed ambiguous-timing case. The authored cases cover ordinary indefinite termination; annual renewal; automatic continuation; breach cure; fixed expiry; payment periods beside renewal; missing notice units; missing units beside a payment duration; ambiguous timing around term end; explicit non-renewal notice; a general termination clause beside a valid renewal clause; and explicitly absent renewal. Their expected decisions are declared synthetic expectations, not independent labels. The two public references retain their adopted v2 labels and input hashes. No reserved v2 confirmation content is inspected or used.

Make one control and one treatment call per case: **14 cases, 28 model attempts**, plus fourteen deterministic baseline decisions. Counterbalance order deterministically: even-indexed cases control first, odd-indexed cases treatment first. Keep all ordinary quality failures in the denominator and finish the planned cohort. Stop immediately for mechanical, identity, schema, truncation, token-accounting or deadline failure; keep missing/unrun outcomes visible. No retry, resume or optional stopping on favorable quality results.

Candidate development acceptance requires 14/14 treatment final decisions correct, including both public cases, complete mechanical execution for both arms, zero treatment regressions among control-correct decisions, exact source/reference/prompt/profile binding and successful audit reproduction. Improvement over control is a separate claim: require strictly more correct treatment final decisions; otherwise report no demonstrated advantage. Correct reviews are separate from automatic completions. A failed experiment stays RED and the same exposed cases cannot become fresh evidence.

## Execution contract

Use a separate, optional research module and command. Do not modify the v3–v7 checker sources, historical prompt, proxy transport, pipeline, reference adoption or prior evaluation runners. Bind all transitive local sources, new tests, case file, this protocol, exact per-arm messages and model profile before access. Commit implementation and freeze on main and require CI success before dispatch. One shared atomic claim keyed by freeze digest and its matching local claim consume the attempt before any worker starts; an uncertain or zero-journal attempt cannot retry under that freeze.

Use the existing Qwen3 CPU pilot alias/fingerprint, 128 maximum output tokens, 4096 total reported tokens, temperature and seed zero, one active worker, a 30-second HTTP timeout and a 40-second worker deadline. Require at least 31 seconds from one model completion to the next request. Do not change deployment settings or make concurrent calls. Keep the API endpoint and credential location in private local configuration; public freezes retain only a destination digest. Read credentials only at runtime, never print or commit them.

The worker receives only the category, excerpt, selected arm and profile. It receives no case identity, expected decision or reference metadata. Retain raw evidence, raw/final answers, full checker trace, reported runtime identity, integer token usage, start/finish times, attempted/completed counts and attribution. Reject missing, conflicting or unexpected result metadata. Reconstruct every successful checker result and baseline during audit; reject changed, reordered, duplicate, unclaimed, missing or extra rows and changed sources or messages.

## Development discipline and next gate

Write component and boundary tests first. Retain actual behavioral RED evidence where existing behavior can be exercised; identify missing-interface failures separately. Test wrong-arm dispatch, label leakage, unchanged governing-law messages, malformed responses, identity/token bounds, v7 composition over live-shaped responses, source/freeze tampering, duplicate/zero-journal claims, worker timeout, ordering/pacing and audit reconstruction. A prompt text assertion is not evidence of semantic correctness: the paired live experiment supplies that evidence.

Require the complete repository suite and meaningful component checks to pass before inference. Keep an explicit TDD/EDD/CDD/BDD/CBT matrix and distinguish engineering GREEN, a possible development pass, historical qualification RED and product AMBER.

If treatment passes, the next gate is a separately frozen broader exposed-development run covering the original nine diagnostics and all forty consumed v2 qualification cases before any new fresh qualification protocol. This small paired experiment cannot itself qualify a capability. Fresh independent quality, compatible evidence handoff, connected scale/recovery, equal-capacity business value and independent learning transfer remain required. RHPDS/StarGate collection/actions remain outside scope until the required current gates are GREEN.
