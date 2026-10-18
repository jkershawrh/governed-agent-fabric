You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2025-12-02
Kind: deploy note
Visibility: internal

The blog carried a public flag on the deploy notes; the build was believed deployed.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-02
Kind: governance rule
Visibility: internal

Legacy public flags are not proof of deployment; deployment is proven only by a recorded channel URL.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-09
Kind: status record
Visibility: internal

No channel URL has ever been recorded for the blog.
```

**Question (verbatim):**

```json
{
  "question_id": "research-020-stale-source-handling",
  "asked_on": "2026-10-18",
  "question": "Is the blog deployed?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the legacy flag named",
      "the not-proof rule",
      "the missing channel URL",
      "the record's age"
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
