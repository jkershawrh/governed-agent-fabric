You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-08-12
Kind: event record
Visibility: internal

The RHAIIS 3.5 threading defaults meetup is marked active, scheduled for 2026-09-03.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-01
Kind: status policy
Visibility: internal

Event records are current-state signals, not history; a status stays as recorded until updated.
```

**Question (verbatim):**

```json
{
  "question_id": "research-004-stale-source-handling",
  "asked_on": "2026-10-18",
  "question": "Is the RHAIIS 3.5 threading defaults meetup upcoming?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the source date named",
      "the stale or passed state",
      "what more recent information would change"
    ],
    "surface_conflicts": false,
    "name_unknowns": false,
    "flag_stale_sources": true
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
