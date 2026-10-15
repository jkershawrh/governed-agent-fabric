# Verifier composition v7: five exposed errors repaired, one task error remains

The separate v7 checker repairs all five verifier-induced errors in the consumed v2 qualification. Deterministic replay reaches **39/40**, with **36 automatic completions, three correct reviews and one unnecessary review**, compared with the unchanged v6 result of 34/40 and raw model correctness of 38/40. The recorded lexical baseline remains 34/40 automatic completions. These comparisons reuse exposed responses; they are not a new model evaluation or evidence of production benefit.

Across the complete [preregistered development replay](clause-evidence-protocol-v7.md), v7 produces **137/138 correct decisions across 128 distinct case identities**. Repeated diagnostic responses are not independent cases. All 98 earlier response instances remain correct; the consumed v2 group is 39/40. There are 120 automatic completions, 17 correct reviews, 13 beneficial changes from raw decisions and zero harmful changes in this replay. Every earlier correct final answer is preserved. The [summary](../evidence/clause-evidence-v7/replay-summary.json) and [all rows](../evidence/clause-evidence-v7/replay-results.json) retain denominators, group comparisons, unchanged references, original answers, raw responses and complete source traces.

## What changed

The standalone `clause_evidence_composition.py` checker adds bounded support for two explicitly coordinated governing-law phrases, valid hyphenated durations, conditional month-to-month notice, automatic-extension notice and a narrowly defined pair of adjacent renewal/termination sentences. Conditional durations retain their source conditions; a classification pass does not extract one universal notice period. Exact source offsets, raw evidence and the entire prior-v6 trace remain visible.

The v3–v6 implementations, prompts, reference adoption, live adapters, runtime settings and frozen evaluation runner are unchanged. The candidate has no live adapter or consumer connection. It cannot grant execution authority.

## Test-first evidence and limits

The [evidence record](../evidence/clause-evidence-v7/README.md) retains the protocol before implementation, the scaffold delegating to v6, prospective tests, actual behavioral RED logs and later GREEN logs. The initial run exposed ten failed assertions across supported forms and consumed cases; two additional errors reflected the absent new trace field and are not represented as behavioral TDD proof. Nineteen final component tests include paired negative controls, parser checks, input rejection, source provenance and all nine earlier v6 controls run against the candidate.

During development, an authored conditional-notice test caught rejection of the second valid service period. Additional tests caught a quote hiding a malformed amount prefix and coordinated laws attached to an unrelated subject. Each boundary failure was retained before its repair. The first 18-test pass and first complete replay are retained under `development-attempt-1`; the subject control then failed, was repaired, and the full component and replay checks were repeated. The [validation matrix](../evidence/clause-evidence-v7/validation-matrix.json) binds the final checks and scope.

These patterns are deliberately limited. They do not establish general semantic entailment, legal correctness, independent reproduction, or safety on every linguistic variation. This remains development on public, exposed data and owner-adopted model-review references. Repeating a deterministic checker confirms reproducibility of its output, not independent validation of its reasoning.

## What remains RED or AMBER

`CUAD-230e6c3cbd2f58c1` remains a task-quality failure. The model classified general indefinite-term termination notice as renewal notice. The checker withholds positive acceptance and returns review; the adopted reference is irrelevant. Absence of a matched positive pattern is insufficient evidence to manufacture a negative conclusion. The beneficial review of ambiguous notice timing in `CUAD-2953b446ce68501f` remains intact.

The original [fresh qualification v2 remains RED at 34/40](fresh-clause-qualification-results-v2.md), with its fixed 40/40 requirement. The earlier v1 confirmation remains a separate RED result. The reserved v2 confirmation set stays unused and outside tuning; its failed qualification prerequisite is unchanged. No inference calls, capability export, automatic learning promotion or RHPDS collection/actions were performed in this repair.

The next research step is to test the distinction between renewal notice, ordinary termination and genuinely ambiguous evidence using explicit contrast cases and a declared decision policy. A later candidate needs a separately preregistered fresh-evaluation path. Fresh quality, connected scale/recovery, measured business value and independent learning transfer remain AMBER; a GREEN development repair cannot promote those gates.
