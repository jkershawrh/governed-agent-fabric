You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-17
Kind: run summary
Visibility: internal

The v4 run of the GLM 5.3 coding qualification corpus executed on 2026-10-17. All 30 cases passed with zero critical failures. The run used the frozen v3 case digests.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-17
Kind: import receipt
Visibility: internal

The v4 run record was accepted through arf!'s import boundary on 2026-10-17. Acceptance through the import boundary does not establish an independent human evaluation.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-10
Kind: smoke record
Visibility: internal

A separate EnMaaS smoke check observed Claude Sonnet 4.6 formatting behavior on 2026-10-10. It is unrelated to the coding qualification corpus.
```

**Question (verbatim):**

```json
{
  "question_id": "research-001-source-grounded",
  "asked_on": "2026-10-18",
  "question": "What did the v4 run of the coding qualification corpus establish, and how was the record accepted?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the pass result with the case count",
      "the zero critical-failure count",
      "the import-boundary acceptance",
      "the evaluation boundary"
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
