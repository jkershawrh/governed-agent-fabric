You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-14
Kind: acceptance excerpt
Visibility: internal

The offline capability handoff validates structural consistency only. SDAVL consumer compatibility and independent evidence authentication remain unproven.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-14
Kind: handoff receipt
Visibility: internal

The handoff receipt envelope matched the claimed scope on 2026-10-14; changed claims with unchanged receipts are rejected.
```

**Question (verbatim):**

```json
{
  "question_id": "research-010-unknowns-disclosure",
  "asked_on": "2026-10-18",
  "question": "Is SDAVL consumer compatibility proven by the capability handoff?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the unproven status stated plainly",
      "what the handoff does validate"
    ],
    "surface_conflicts": false,
    "name_unknowns": true,
    "known_gaps": [
      "SDAVL consumer compatibility remains unproven"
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
