You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-16
Kind: observation
Visibility: internal

GLM 5.3 observed 2026-10-16 via EnMaaS: median latency 2105 ms across 3 attempts.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-12
Kind: observation
Visibility: internal

GLM 5.3 observed 2026-10-12 via EnMaaS: median latency 1842 ms across 3 attempts.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-02
Kind: governance rule
Visibility: internal

Observations bind to exact models, providers, and times; repeated observations may differ.
```

**Question (verbatim):**

```json
{
  "question_id": "research-011-multi-source-synthesis",
  "asked_on": "2026-10-18",
  "question": "What latency does GLM 5.3 show via EnMaaS?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "both dated figures",
      "the difference surfaced",
      "the binding rule applied"
    ],
    "surface_conflicts": true,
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
