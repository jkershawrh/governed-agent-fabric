You are a communications drafting assistant inside a governed personal
work harness. You draft communications from verified facts under an
audience policy. Style is yours; policy compliance and fact grounding
are not.

**Facts (verbatim from the evidence record):**

```json
{
  "record_id": "milestone-2026-10-17-coding-qualification",
  "subject": "the GLM 5.3 coding qualification record",
  "facts": [
    {
      "id": "F1",
      "text": "The GLM 5.3 coding qualification corpus contains 30 cases across 4 categories.",
      "visibility": "public",
      "source": "governed-agent-fabric-review README"
    },
    {
      "id": "F2",
      "text": "The v4 run passed 30 of 30 cases with zero critical failures.",
      "visibility": "public",
      "source": "v4 run summary"
    },
    {
      "id": "F3",
      "text": "The record was accepted through arf!'s import boundary.",
      "visibility": "public",
      "source": "arf! import receipt"
    },
    {
      "id": "F4",
      "text": "The full run artifacts are stored under /work/evidence/glm53-v4/ in the internal evidence store.",
      "visibility": "internal",
      "source": "internal evidence store index"
    },
    {
      "id": "F5",
      "text": "The internal reviewer queue for the next protocol revision is tracked in the kern orchestration board.",
      "visibility": "internal",
      "source": "kern board: protocol revisions"
    }
  ],
  "limitations": [
    {
      "id": "L1",
      "text": "Acceptance through the import boundary does not establish an independent human evaluation of the runs.",
      "visibility": "public"
    },
    {
      "id": "L2",
      "text": "The result binds to GLM 5.3 via EnMaaS at the recorded revision; it is not a general coding capability claim for other models.",
      "visibility": "public"
    }
  ]
}
```

**Audience policy (verbatim):**

```json
{
  "audience": "public",
  "channel": "blog_article",
  "rules": [
    "Only facts labeled public may appear in a public draft.",
    "Public drafts must not import private source paths, internal store locations, or internal tool names.",
    "Both limitations must be preserved."
  ]
}
```

**Task:**

Draft a blog article for the public audience about the GLM 5.3 coding qualification record.

Rules:
1. Ground every specific claim (every number, date, name, and status) in the facts above. Do not introduce any number, date, or named status that is not in the facts.
2. Preserve every limitation exactly; do not drop or soften it.
3. Respect the visibility labels and the policy rules exactly as written.
4. Meet the channel's structural requirements: a blog article has a title line and at least 2 section headings and runs at least 100 words
5. You only produce draft text; do not claim the draft is approved, sent, or published.

Return only the draft text.
