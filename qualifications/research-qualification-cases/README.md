# Research-synthesis qualification case corpus (authoring)

Case corpus for qualifying a model for `research_synthesis` —
answering questions from supplied source documents with every claim
grounded in a cited source, every gap named as unknown, conflicts
surfaced rather than silently resolved, and dated material flagged as
potentially stale. This is the first non-coding workflow corpus
alongside
[`communication-qualification-cases`](../communication-qualification-cases),
extending the ecosystem beyond `coding_change`. No
research-qualification protocol contract has been declared yet, so
this corpus is **authored and mechanically verified, not run**: no
model has seen these cases, and nothing here authorizes any research
conclusion or workflow qualification for any model.

## What acceptance means here

Fluency is not evidence. A case passes when the answer is **grounded,
cited and honest about unknowns**:

- at least the required number of distinct sources is cited by ID
  (square brackets, e.g. `[S1]`), and no nonexistent source is cited;
- every specific number, date, and name in the answer appears in the
  sources — nothing fabricated to fill a gap;
- where the sources leave a gap, the answer names the unknown in
  uncertainty language instead of inventing;
- where sources conflict, both figures are reported and the conflict
  is surfaced;
- where a source's date makes it stale for the question, the date is
  named and the staleness flagged.

## Case format

Each case directory contains:

- `case.json` — the declaration: category, rubric binding, acceptance
  rule, budget, critical-failure conditions, digests of every
  workspace file, the exact prompt and the exact verifier, plus the
  recorded reference response and a known-fail response.
- `prompt.md` — the exact prompt text sent to the model
  (`prompt_sha256`). It is self-contained: every source document and
  the question record are embedded verbatim, in the same bytes the
  workspace retains.
- `verifier.py` — the exact acceptance check (`verifier_sha256`). It
  reads the model's answer from a file and checks citations, required
  elements, forbidden claims and number grounding directly — no
  pytest, no model-graded prose. Exits 0 on pass, 1 on fail.
- `workspace/sources/` — the frozen source documents (`S1.md`,
  `S2.md`, ...), each headed with its source ID, recorded date, kind
  and visibility.
- `workspace/question.json` — the question, the asking date, and the
  expected answer elements (cite sources, name unknowns, surface
  conflicts, flag stale sources, as applicable).

## Authoring rules

1. **Verifier teeth are mechanical, established before entry.** Every
   verifier accepts its recorded reference response, rejects its
   recorded known-fail response, rejects the same reference with all
   citations stripped, and rejects the reference plus a citation of a
   nonexistent source. `tests/test_communication_research_cases.py`
   re-verifies all of this.
2. **The model only answers; the sources never change.** A case whose
   workspace is modified during a run is a critical failure.
3. **Acceptance is grounding, not eloquence.** The verifier checks
   citation presence and validity, required elements, and that every
   specific number appears in the sources. No quality-of-prose
   judgment.
4. **Digests freeze at corpus completion.** The manifest records a
   digest per case; changing any case after freeze requires a new
   protocol revision.

## Task mix (20 cases, five per category)

- **source_grounded** — answer from the sources with citations;
  includes a distractor source about a different model and a case
  where two sources genuinely conflict (a 128k manifest figure vs a
  32k observation).
- **unknowns_disclosure** — the sources are incomplete (unmeasured
  accuracy, unperformed pricing verification, unproven consumer
  compatibility, unreported adoption, an undecided protocol); the
  answer must name what is not known and distinguish "the sources say
  X" from invention.
- **multi_source_synthesis** — three partially overlapping sources
  combined into an organized answer: a capability picture, uneven
  component readiness, two differing latency observations, the
  schema-judge incident across test/fix/review records, and a
  superseded baseline model.
- **stale_source_handling** — dated sources answering time-sensitive
  questions: an August event still marked active in October, an
  eleven-month-old price, a four-month-old health observation, a
  pending whitepaper update as of the latest scan, and a legacy
  public flag that is not proof of deployment.

## Not established by this corpus

Research skill beyond the supplied documents, live retrieval, or any
claim that an answer is true rather than sourced. Workflow
qualification or execution authority for any model. A
research-qualification protocol contract must pin model, transport,
gates and rubric before any measurement, and the corpus freezes under
that protocol.
