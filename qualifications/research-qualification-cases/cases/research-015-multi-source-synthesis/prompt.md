You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-03
Kind: failing-test record
Visibility: internal

The schema-case judges crashed on valid documents: three judges (cases 018, 020, 029) failed any valid document with a missing integer type mapping.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-17
Kind: fix record
Visibility: internal

The v3 re-freeze added the missing integer type mapping to the three judges; tasks, prompts, gates and all other cases stayed byte-identical.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-17
Kind: review verdict
Visibility: internal

The model's v2 outputs pass the fixed judges; the fix corrects the judges, not the model outputs.
```

**Question (verbatim):**

```json
{
  "question_id": "research-015-multi-source-synthesis",
  "asked_on": "2026-10-18",
  "question": "What happened with the schema-case judges, and what was done?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "the crash and its cause",
      "the fix and its scope",
      "the verification outcome",
      "the sequence connected across sources"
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
