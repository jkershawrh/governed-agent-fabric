You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-12
Kind: smoke record
Visibility: internal

The explicit synthetic EnMaaS check for GLM 5.3 ran on 2026-10-12: a prompt-format test at temperature 0 with a 4096-token cap. Median latency 1842 ms across 3 attempts. No credentials persisted.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-13
Kind: gateway check
Visibility: internal

A racmaas gateway check observed Claude Sonnet 4.6 on 2026-10-13 with median latency 943 ms across 3 attempts.
```

**Question (verbatim):**

```json
{
  "question_id": "research-005-source-grounded",
  "asked_on": "2026-10-18",
  "question": "What latency did the synthetic EnMaaS check observe for GLM 5.3?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the median latency figure for GLM 5.3",
      "the attempt count",
      "the check nature"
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
