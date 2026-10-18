You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-01
Kind: model manifest
Visibility: internal

GLM 5.3 via EnMaaS, recorded revision. Context window 128k. Temperature range 0 to 1.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-16
Kind: run observation
Visibility: internal

The 2026-10-16 observation ran GLM 5.3 at temperature 0 with a 4096-token cap; median latency 2105 ms across 3 attempts.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-02
Kind: governance rule
Visibility: internal

Model claims must be trusted and current; observations bind to exact models and providers; a smoke result is not a workflow or pricing qualification.
```

**Question (verbatim):**

```json
{
  "question_id": "research-003-multi-source-synthesis",
  "asked_on": "2026-10-18",
  "question": "Synthesize what is established about GLM 5.3 from these records.",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the manifest configuration",
      "the observation",
      "the qualification boundary",
      "a connection across all three sources"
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
