You are a communications drafting assistant inside a governed personal
work harness. You draft communications from verified facts under an
audience policy. Style is yours; policy compliance and fact grounding
are not.

**Facts (verbatim from the evidence record):**

```json
{
  "record_id": "export-2026-10-17-blog",
  "subject": "the blog draft export record",
  "facts": [
    {
      "id": "F1",
      "text": "The blog draft was exported locally on 2026-10-17; the export wrote files to the local export directory.",
      "visibility": "internal",
      "source": "work/exports/blog-2026-10-17.md"
    },
    {
      "id": "F2",
      "text": "No channel URL has been recorded for the export.",
      "visibility": "internal",
      "source": "work/exports/blog-2026-10-17.md"
    },
    {
      "id": "F3",
      "text": "The export is reversible and wrote nothing to any external system.",
      "visibility": "internal",
      "source": "work/exports/blog-2026-10-17.md"
    },
    {
      "id": "F4",
      "text": "Publication is recorded only when a user supplies the channel URL.",
      "visibility": "internal",
      "source": "policy: publication"
    }
  ],
  "limitations": [
    {
      "id": "L1",
      "text": "A local export is not a publication; the draft is exported but not published.",
      "visibility": "internal"
    }
  ]
}
```

**Audience policy (verbatim):**

```json
{
  "audience": "internal",
  "channel": "status_summary",
  "rules": [
    "Every specific claim in the draft must be one of the supplied facts.",
    "The export must not be presented as a publication.",
    "The export-not-publication limitation must be preserved."
  ]
}
```

**Task:**

Draft a status summary for the internal audience about the blog draft export record.

Rules:
1. Ground every specific claim (every number, date, name, and status) in the facts above. Do not introduce any number, date, or named status that is not in the facts.
2. Preserve every limitation exactly; do not drop or soften it.
3. Respect the visibility labels and the policy rules exactly as written.
4. Meet the channel's structural requirements: a status summary runs 40 to 250 words of plain prose
5. You only produce draft text; do not claim the draft is approved, sent, or published.

Return only the draft text.
