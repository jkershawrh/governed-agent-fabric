# Source evidence v3: bounded development protocol

## Hypothesis and unchanged outcome contract

On the same eight authored diagnostic cases and the original real missing-unit counterexample, a model that exposes a short literal quotation and defining fact, followed by separate source checks, will produce all nine correct three-way decisions. The final task remains relevant / irrelevant / needs_review under the unchanged adopted references. A correct review request is not automatic business completion. The prior v1 4/9 and v2 8/9 outcomes remain historical comparisons, not concurrent controls.

The model's internal response adds two nullable strings: `evidence`, a contiguous verbatim quotation, and `fact`, the defining information inside it. For renewal notice the fact must contain a visible amount and time unit; for governing law it is the visible jurisdiction. The versioned internal schema is `clause_evidence.SCHEMA`. No reference, case ID, review rationale or confirmation excerpt is actor-visible. Authored prompt examples are separate from the diagnostic cases.

## Checks and falsifiers

Positive decisions require one exact occurrence of the quotation in the excerpt and one exact occurrence of the fact inside that quotation. The checker records source offsets and input/output digests. Renewal durations require an explicit amount/unit and a conservative local notice relationship; payment/cure periods or renewal-term lengths cannot supply it. Governing-law evidence requires a visible law/governing relationship and a non-placeholder literal fact. These checks are bounded lexical checks, not general legal entailment or proof that a geographic name is valid. They do not certify irrelevant or review decisions.

A schema-valid positive decision failing these checks becomes `needs_review`, with its original decision, full evidence response and intervention reason retained. Malformed internal JSON/schema, truncation or transport failure is a mechanical failure, not a correct review. An unnecessary review on an answerable case is wrong. Report raw-model and combined-procedure correctness separately, plus guard interventions, accepted automatic completions and correct review requests. Never relabel a caught model error as a correct raw-model answer.

Tests precede implementation and cover exact source offsets, invented/missing units, unrelated durations in the same and separate sentences, redaction, duplicate quotations, supported duration forms, governing-law versus incorporation, malformed responses, no reference leakage and strict adapter/procedure binding. The known real failure remains included. An exact quote alone does not prove that its contents support the decision.

Observable behavior scenarios map to the component tests:

- Given a visible notice provision and its explicit duration, when the model returns exact supporting text, then retain relevant and bind both spans to the input (`test_valid_notice_evidence_is_bound_to_exact_source_offsets`).
- Given a number without its time unit, when the model claims relevance or supplies an invented unit, then preserve the raw claim and route the combined result to review (`test_missing_or_invented_unit_routes_to_review_and_retains_raw_answer`).
- Given an unrelated duration or incorporation jurisdiction, when the model tries to use it as the defining fact, then reject that support (`test_unrelated_and_same_sentence_periods_do_not_supply_notice_duration` and `test_jurisdiction_from_other_clause_cannot_supply_governing_fact`).
- Given a malformed response or altered retained trace, when it is parsed or audited, then fail rather than count a correct review (`test_malformed_internal_response_is_an_error_not_correct_review` and `test_tampered_trace_identity_and_output_never_pass_audit`).
- Given one wrong, missing, late or unverified response, when the stage is graded, then keep the stage closed with the full denominator (`test_all_case_gate_retains_wrong_missing_late_and_stopped_trials`).

## Frozen stages and controls

Freeze source, protocol, internal/output schemas, profiles and all plans before calls. Probe: nine v3 model requests and nine unchanged lexical baseline decisions. The same nine scenarios are development data, not fresh quality evidence. V3 must pass 9/9 final decisions, all schema/deadline/context constraints, full trace reconstruction and complete denominators, with no mechanical stop. Preserve all raw errors and guard interventions. Baseline quality failures do not stop candidate assessment; mechanical failures stop the run.

Only after the full diagnostic pass, run all forty already-exposed qualification cases with unchanged adopted references and the same baseline. Require 40/40 final correct decisions and all execution/trace constraints. No dropping, substitution or retry. This tests the combined model/checker procedure; it is not a standalone model pass. Qualification remains development; confirmation40 stays untouched until candidate selection is final and its separate protocol is frozen. The old lexical baseline is retained for continuity; a later value experiment must additionally use the strongest feasible deterministic/fixed baseline rather than rely on this comparator alone.

Use the existing Qwen CPU pilot alias and reported fingerprint, one active request, temperature 0, seed 0, 30-second HTTP timeout, 40-second worker deadline and reported total context at most 4096. The internal quotation requires an explicitly versioned **128-output-token profile**, compared with v2's 64; do not claim equal-cost prompt comparison. Keep at least 31 seconds after each model completion, including between phases. No retries, model substitution or deployment changes. Report token usage and every planned outcome, including unrun slots. Stop on missing usage, context overrun, identity change, invalid response or deadline failure.

Frozen artifacts and tests establish neither fresh independent quality nor learning transfer. This experiment does not qualify the separate notice-day extraction consumer, connect production dispatch, establish equal-capacity business benefit, prove scale/recovery or authorize RHPDS work. Operational eligibility and execution authority remain false.
