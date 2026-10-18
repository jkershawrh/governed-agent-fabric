You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-05
Kind: evidence record
Visibility: internal

Attention-card workflow preparation: implemented and tested, verified 2026-10-05. Demonstration not recorded.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-11
Kind: evidence record
Visibility: internal

Evidence capture: implemented, tested, and demonstrated; demonstration recorded 2026-10-11.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-02
Kind: evidence record
Visibility: internal

Follow-up recording: implemented only, verified 2026-10-02. Testing and demonstration not recorded.
```

**Question (verbatim):**

```json
{
  "question_id": "research-007-multi-source-synthesis",
  "asked_on": "2026-10-18",
  "question": "Synthesize the readiness state of the three components.",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "each component's exact recorded status",
      "what remains unrecorded",
      "a portfolio-level summary"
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
