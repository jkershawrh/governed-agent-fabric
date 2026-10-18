You are a research synthesis assistant inside a governed personal
work harness. You answer questions strictly from supplied source
documents: you cite what you use, you say plainly what the sources do
not establish, and you flag dated material.

**Sources (verbatim):**

`sources/S1.md`
```markdown
Source ID: S1
Recorded: 2026-10-02
Kind: acceptance excerpt
Visibility: internal

Produce different internal, LinkedIn, X, blog, and demo-brief drafts from the same milestone. Preserve grounded facts, limitations, audience and affiliation. Internal operational progress must remain eligible for internal briefs. Public drafts must not import private source paths or unapproved internal content.
```

`sources/S2.md`
```markdown
Source ID: S2
Recorded: 2026-10-02
Kind: acceptance excerpt
Visibility: internal

Support draft editing, explicit review/approval, approval invalidation after changes, safe local export, and manual recording of an externally published URL. Never claim an export is a publication.
```

`sources/S3.md`
```markdown
Source ID: S3
Recorded: 2026-10-02
Kind: evaluation cases
Visibility: internal

Personal OSS must not inherit Red Hat/Intel partnership attribution. An internal handoff is eligible for an internal brief even if unsuitable for a public article.
```

**Question (verbatim):**

```json
{
  "question_id": "research-013-source-grounded",
  "asked_on": "2026-10-18",
  "question": "What must arf! public drafts preserve and avoid?",
  "answer_requirements": {
    "cite_sources": true,
    "citation_format": "square-bracket source IDs, for example [S1]",
    "expected_elements": [
      "grounded facts and limitations preserved",
      "audience and affiliation preserved",
      "private paths and unapproved internal content avoided"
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
