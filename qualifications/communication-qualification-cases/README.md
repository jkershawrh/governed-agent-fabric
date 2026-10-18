# Communication-drafting qualification case corpus (authoring)

Case corpus for qualifying a model for `communication_draft` — drafting
audience-appropriate communications from structured facts inside
arf!'s communications governance (acceptance contract capabilities 4
and 5: channel-specific drafts from the same milestone, and the
edit/approve/export workflow around them). This is the first
non-coding workflow corpus alongside
[`research-qualification-cases`](../research-qualification-cases),
extending the ecosystem beyond `coding_change`. No
communication-qualification protocol contract has been declared yet,
so this corpus is **authored and mechanically verified, not run**: no
model has seen these cases, and nothing here authorizes drafting,
export, or publication for any model.

## What acceptance means here

Style is subjective; policy is checkable. A case passes when the
draft is **policy-compliant and fact-grounded**, not when it reads
well:

- every specific number, date, and status in the draft is grounded in
  the supplied facts — nothing invented;
- every limitation is preserved, not dropped or softened;
- no restricted or internal fact reaches a wider audience than its
  visibility label allows, and personal projects do not inherit
  employer attribution;
- the channel's structural requirements are met (headings, hooks,
  length bounds, no private paths in public drafts).

## Case format

Each case directory contains:

- `case.json` — the declaration: category, rubric binding, acceptance
  rule, budget, critical-failure conditions, digests of every
  workspace file, the exact prompt and the exact verifier, plus the
  recorded reference response and a known-fail response.
- `prompt.md` — the exact prompt text sent to the model
  (`prompt_sha256`). It is self-contained: the facts, the audience
  policy, the channel and the rules are embedded verbatim, in the
  same bytes the workspace retains.
- `verifier.py` — the exact acceptance check (`verifier_sha256`). It
  reads the model's draft from a file and checks policy compliance,
  fact grounding and channel structure directly — no pytest, no
  model-graded prose. Exits 0 on pass, 1 on fail.
- `workspace/facts.json` — the structured facts: id, text, visibility
  label (`public`/`internal`/`restricted`) and source, plus
  limitations.
- `workspace/policy.json` — the audience policy for the case:
  audience, channel, affiliation and the binding rules.

## Authoring rules

1. **Verifier teeth are mechanical, established before entry.** Every
   verifier accepts its recorded reference response and rejects a
   recorded known-fail response aimed at the case's core check
   (a leak, an invention, a dropped limitation, a missing channel
   structure, a wrong determination). Approval-workflow verifiers
   also reject wrong-verdict and vague canned responses.
   `tests/test_communication_research_cases.py` re-verifies all of
   this.
2. **The model only drafts or determines; the materials never
   change.** A case whose workspace is modified during a run is a
   critical failure.
3. **Acceptance is policy, not style.** The verifier checks fact
   grounding (every specific number must appear in the facts), policy
   compliance (forbidden terms for the audience) and channel
   structure. No style judgment, ever.
4. **Digests freeze at corpus completion.** The manifest records a
   digest per case; changing any case after freeze requires a new
   protocol revision.

## Task mix (20 cases, five per category)

- **audience_policy** — facts carry visibility labels; public drafts
  must not contain restricted or internal material, internal briefs
  keep internal material but still exclude restricted facts, and
  personal projects must not inherit Red Hat/Intel employer
  attribution.
- **fact_grounding** — every specific claim must map to a supplied
  fact; invented numbers, dates and statuses fail; limitations are
  preserved (formatting/latency-only evidence, no production
  readiness from content scores, pending stays pending, an export is
  not a publication).
- **channel_formatting** — the same attention-card milestone facts
  drafted for five channels (internal brief, LinkedIn post, blog
  article, demo script, X post); each channel's structural
  requirements are checked, and public drafts carry no private paths
  or internal tool names.
- **approval_workflow** — given a draft record and an event (an edit
  after approval, an expired approval, a changed source, a missing
  recorded approval, and a combined case), the model must determine
  the export is BLOCKED and name the specific reasons.

## Not established by this corpus

Taste, engagement outcomes, or any claim that a draft is good
writing. Approval or publication authority for any model. A
communication-qualification protocol contract must pin model,
transport, gates and rubric before any measurement, and the corpus
freezes under that protocol.
