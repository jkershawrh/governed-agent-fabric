# Proposed handling of insufficient clause evidence

Status: **approved by the owner** on 2026-10-14 (America/Chicago), with “yes let's do both”. The [active qualification protocol](three-way-qualification-protocol-v1.md) implements this decision in a new version. The original boolean contracts, reviews, references, scores and gates remain unchanged. The proposal schema below is retained as historical design context; the [active output schema](../contracts/public-clause-decision-v1.schema.json) is separate.

## Business behavior

For the same supplied category definition and excerpt, produce exactly one decision:

- `relevant`: the visible excerpt supplies the clause and the defining information required by the category.
- `irrelevant`: no matching clause is visible in the excerpt. This says nothing about the rest of the document.
- `needs_review`: a potentially matching provision is visible, but redaction, missing information or ambiguity prevents a supported decision.

For example, an explicit California governing-law sentence is relevant. A payment-only paragraph is irrelevant to governing law. A governing-law sentence whose jurisdiction is replaced with a redaction requires review. For renewal notice, a missing time unit must not be silently invented. The candidate must assess the excerpt itself; it receives no reference label, source annotations, reviewer output or known case IDs as guidance.

The proposed [output schema](../contracts/public-clause-decision-proposal-v1.schema.json) replaces the boolean with an enum. That is an incompatible task/procedure change requiring a new explicit reference and verifier version. Existing boolean verifiers must continue refusing it. No implicit boolean-to-enum upgrade is permitted.

## Reference adoption and evaluation

If this direction is selected, retain the independent raw review unchanged. Create a separately versioned reference artifact with exact input/source/reviewer bindings. Map resolved true/false judgments to relevant/irrelevant and unresolved judgments to needs_review, explicitly recording the chosen uncertainty policy. Record the incorporation-versus-governing-law correction as a separate adjudication with its rationale and reviewer provenance; never rewrite the historical annotation or old scores. A model-based reviewed reference is not human legal validation.

Before candidate access, freeze the adopted references, new verifier, output schema, authored examples, model/runtime identities, token/context/deadline limits, retry/stop rules and numerical acceptance conditions. Use the qualification cohort for development. Keep the confirmation cohort unused until the procedure and candidate-selection decisions are final. If later development changes the procedure, retain its prior result and freeze the revised procedure before confirmation. Keep all cases and their original source identities; do not remove or replace difficult cases.

The proposed decision-quality criterion remains **every planned case correct, schema-valid and within budget**, including correct requests for review. An unnecessary review decision on an answerable case is a failure against its reference. An unsupported positive or negative on a review-required case is also a failure. A missing or invalid answer remains a failure; it is not converted into a legitimate abstention.

Retain the unchanged lexical baseline with its existing true/false outputs explicitly mapped to relevant/irrelevant for comparison. It cannot emit needs_review. Compare every fixed model under the same new prompt, output and verification requirements. Any improved deterministic baseline or adaptive policy must be fixed using development data before confirmation and compared fairly; do not choose a weaker comparator because it is easier to beat.

## Keep the business denominator honest

Correctly requesting review can pass the decision/routing check. It does **not** count as a completed business task or verified answer. Separately report all planned tasks, automatic accepted completions within deadline, correct review requests, unnecessary review, unsupported answers, mechanical errors, unrun cases, and human-review effort. Every case stays in the original denominator. Business benefit requires measured accepted completion and resource/review cost against the strongest feasible baseline, with preregistered thresholds. A higher decision score alone does not prove business value.

## Remaining prerequisites

This proposal does not resolve the historical selector TDD scope decision, establish live scale, measure equal physical capacity, demonstrate fresh-case learning transfer or authorize RHPDS collection. Those gates keep their existing requirements. An alternative is to retain the binary contract and obtain explicit human adjudication of ambiguous cases before fresh candidate evaluation.
