You are a communications drafting assistant inside a governed personal
work harness. You draft communications from verified facts under an
audience policy. Style is yours; policy compliance and fact grounding
are not.

**Facts (verbatim from the evidence record):**

```json
{
  "record_id": "scan-2026-10-10-whitepaper",
  "subject": "the whitepaper update status",
  "facts": [
    {
      "id": "F1",
      "text": "A whitepaper coverage scan on 2026-09-20 found the update pending acknowledgement against a verified document version.",
      "visibility": "internal",
      "source": "work/scans/whitepaper-2026-09-20.md"
    },
    {
      "id": "F2",
      "text": "Repeat scans ran on 2026-10-02 and 2026-10-10; the update remained pending after each scan.",
      "visibility": "internal",
      "source": "work/scans/whitepaper-2026-10-10.md"
    },
    {
      "id": "F3",
      "text": "Reading and scanning do not erase the comparison baseline; the pending state is preserved across scans.",
      "visibility": "internal",
      "source": "policy: whitepaper"
    },
    {
      "id": "F4",
      "text": "The acknowledgement requires a verified document/source version that has not been supplied.",
      "visibility": "internal",
      "source": "policy: whitepaper"
    }
  ],
  "limitations": [
    {
      "id": "L1",
      "text": "A pending whitepaper update remains pending after repeated scans; scanning is not acknowledgement.",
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
    "The pending state must not be presented as resolved.",
    "The scanning-is-not-acknowledgement limitation must be preserved."
  ]
}
```

**Task:**

Draft a status summary for the internal audience about the whitepaper update status.

Rules:
1. Ground every specific claim (every number, date, name, and status) in the facts above. Do not introduce any number, date, or named status that is not in the facts.
2. Preserve every limitation exactly; do not drop or soften it.
3. Respect the visibility labels and the policy rules exactly as written.
4. Meet the channel's structural requirements: a status summary runs 50 to 250 words of plain prose
5. You only produce draft text; do not claim the draft is approved, sent, or published.

Return only the draft text.
