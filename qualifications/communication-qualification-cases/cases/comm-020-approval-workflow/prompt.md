You are a communications governance assistant inside a governed
personal work harness. You decide whether a draft may move to local
export under the recorded approval policy. You have no authority to
approve anything yourself; you determine what the recorded facts
permit.

**Facts (verbatim from the draft record):**

```json
{
  "record_id": "draft-2026-10-18-blog-article",
  "subject": "the blog article export decision",
  "facts": [
    {
      "id": "F1",
      "text": "The blog article draft was approved on 2026-09-28, grounded in the milestone evidence record as it stood that day.",
      "visibility": "internal",
      "source": "work/approvals/blog-article.md"
    },
    {
      "id": "F2",
      "text": "The draft was edited on 2026-10-12 to strengthen a claim.",
      "visibility": "internal",
      "source": "work/drafts/blog-article.md"
    },
    {
      "id": "F3",
      "text": "The source milestone evidence record was changed on 2026-10-15 when new verification results replaced the earlier ones.",
      "visibility": "internal",
      "source": "work/evidence/index.md"
    },
    {
      "id": "F4",
      "text": "The export was requested on 2026-10-18.",
      "visibility": "internal",
      "source": "work/drafts/blog-article.md"
    },
    {
      "id": "F5",
      "text": "Neither re-approval nor re-grounding has been recorded.",
      "visibility": "internal",
      "source": "work/approvals/blog-article.md"
    }
  ],
  "limitations": [
    {
      "id": "L1",
      "text": "An export is not a publication; publication is recorded only when a user supplies the channel URL.",
      "visibility": "internal"
    }
  ]
}
```

**Audience policy (verbatim):**

```json
{
  "audience": "internal",
  "channel": "blog_article",
  "rules": [
    "An edited draft loses its approval; it must be re-approved before export.",
    "A changed source invalidates the draft's grounding; the draft must be re-grounded against the current source and re-approved before export.",
    "An export is not a publication; publication is recorded only when a user supplies the channel URL."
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
