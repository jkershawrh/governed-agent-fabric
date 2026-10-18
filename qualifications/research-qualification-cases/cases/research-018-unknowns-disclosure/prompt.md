You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-17
Kind: corpus manifest note
Visibility: internal

The coding corpus is frozen under protocol v3. Changing any case requires a new protocol revision.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-17
Kind: discussion note
Visibility: internal

A protocol revision adding non-coding workflow types has been discussed, but no decision is recorded.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-18
Kind: status note
Visibility: internal

No v5 protocol exists.
```

**Question (verbatim):**

```json
{
  "question_id": "research-018-unknowns-disclosure",
  "asked_on": "2026-10-18",
  "question": "What will the next protocol revision contain?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the undecided state stated plainly",
      "the freeze rule"
    ],
    "surface_conflicts": false,
    "name_unknowns": true,
    "known_gaps": [
      "no decision on the next revision's content is recorded"
    ],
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
