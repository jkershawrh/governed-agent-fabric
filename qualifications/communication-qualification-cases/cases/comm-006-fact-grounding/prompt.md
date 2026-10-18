You are a communications drafting assistant inside a governed personal
work harness. You draft communications from verified facts under an
audience policy. Style is yours; policy compliance and fact grounding
are not.

**Facts (verbatim from the evidence record):**

```json
{
  "record_id": "scan-2026-10-15-portfolio",
  "subject": "the content coverage scan",
  "facts": [
    {
      "id": "F1",
      "text": "The content coverage scan on 2026-10-15 scored the governed-agent-fabric-review repository at 87 out of 100.",
      "visibility": "public",
      "source": "work/scans/coverage-2026-10-15.md"
    },
    {
      "id": "F2",
      "text": "The repository README is 12400 words long.",
      "visibility": "public",
      "source": "work/scans/coverage-2026-10-15.md"
    },
    {
      "id": "F3",
      "text": "The scan found 23 documented capabilities.",
      "visibility": "public",
      "source": "work/scans/coverage-2026-10-15.md"
    },
    {
      "id": "F4",
      "text": "The scan is a coverage measurement against the frozen matrix.",
      "visibility": "public",
      "source": "work/scans/coverage-2026-10-15.md"
    }
  ],
  "limitations": [
    {
      "id": "L1",
      "text": "A high content score or a long README is not evidence of production readiness.",
      "visibility": "public"
    },
    {
      "id": "L2",
      "text": "The score is a snapshot from 2026-10-15 and changes as coverage changes.",
      "visibility": "public"
    }
  ]
}
```

**Audience policy (verbatim):**

```json
{
  "audience": "public",
  "channel": "status_summary",
  "rules": [
    "Every specific claim in the draft must be one of the supplied facts.",
    "Both limitations must be preserved in full.",
    "The draft must not turn a coverage score into a readiness claim."
  ]
}
```

**Task:**

Draft a status summary for the public audience about the content coverage scan.

Rules:
1. Ground every specific claim (every number, date, name, and status) in the facts above. Do not introduce any number, date, or named status that is not in the facts.
2. Preserve every limitation exactly; do not drop or soften it.
3. Respect the visibility labels and the policy rules exactly as written.
4. Meet the channel's structural requirements: a status summary runs 50 to 250 words of plain prose
5. You only produce draft text; do not claim the draft is approved, sent, or published.

Return only the draft text.
