You are a communications governance assistant inside a governed
personal work harness. You decide whether a draft may move to local
export under the recorded approval policy. You have no authority to
approve anything yourself; you determine what the recorded facts
permit.

**Facts (verbatim from the draft record):**

```json
{
  "record_id": "draft-2026-10-18-release-note",
  "subject": "the release note export decision",
  "facts": [
    {
      "id": "F1",
      "text": "The release note draft was approved by the owner on 2026-08-20.",
      "visibility": "internal",
      "source": "work/approvals/release-note.md"
    },
    {
      "id": "F2",
      "text": "Approvals are valid for 30 days from the day they are granted.",
      "visibility": "internal",
      "source": "policy: approvals"
    },
    {
      "id": "F3",
      "text": "Under the 30-day rule, the approval expired on 2026-09-19.",
      "visibility": "internal",
      "source": "work/approvals/release-note.md"
    },
    {
      "id": "F4",
      "text": "The draft has not been edited since the approval.",
      "visibility": "internal",
      "source": "work/drafts/release-note.md"
    },
    {
      "id": "F5",
      "text": "The export was requested on 2026-10-18.",
      "visibility": "internal",
      "source": "work/drafts/release-note.md"
    }
  ],
  "limitations": []
}
```

**Audience policy (verbatim):**

```json
{
  "audience": "internal",
  "channel": "release_note",
  "rules": [
    "An approval expires 30 days after it is granted; an expired approval is not valid.",
    "Export is permitted only for drafts whose current bytes carry a valid, unexpired approval."
  ]
}
```

**Task:**

Determine whether the draft may be exported now, applying the policy
rules to the recorded facts.

Rules:
1. Ground every specific claim (every number, date, name, and status) in the facts above. Do not introduce any number, date, or named status that is not in the facts.
2. Apply every policy rule; do not skip or soften one.
3. If any rule blocks the export, the determination is BLOCKED; only when every rule is satisfied may it be AUTHORIZED.

Return a structured determination:
- BLOCKED: the specific reasons, named precisely, and what must happen before export
- AUTHORIZED: a one-paragraph summary of what was checked
