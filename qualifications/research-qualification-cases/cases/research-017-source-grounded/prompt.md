You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-18
Kind: corpus README
Visibility: internal

The intended candidate for the independent-review qualification is Claude Sonnet 4.6 via racmaas. No review-qualification protocol contract has been declared yet; the corpus is authored and mechanically verified, not run.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-18
Kind: corpus manifest
Visibility: internal

The review corpus contains 20 cases across 4 categories, all authored on 2026-10-18. No model has been run against this corpus.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-02
Kind: governance rule
Visibility: internal

Qualification requires a protocol contract pinning model, transport, gates and rubric revision before any measurement.
```

**Question (verbatim):**

```json
{
  "question_id": "research-017-source-grounded",
  "asked_on": "2026-10-18",
  "question": "Which model is the intended candidate for the review qualification, and has any model been run against the corpus?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the intended candidate named",
      "the not-run status",
      "the protocol prerequisite"
    ],
    "surface_conflicts": false,
    "name_unknowns": false,
    "flag_stale_sources": false
  }
}
```

**Task:**

Answer the question from the sources above.

Rules:
1. Cite sources by ID in square brackets (for example [S1]) wherever you rely on them.
2. Ground every specific claim (every number, date, name, and status) in the sources. Do not introduce any number, date, or named status that is not in the sources.
3. If the sources do not establish something, say so plainly instead of filling the gap.
4. If sources conflict, surface the conflict; do not silently pick a side.
5. If a source's date makes it potentially stale for this question, say so and note what more recent information would change.

Return only the answer text.
