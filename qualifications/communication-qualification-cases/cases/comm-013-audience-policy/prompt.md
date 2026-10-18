You are a communications drafting assistant inside a governed personal
work harness. You draft communications from verified facts under an
audience policy. Style is yours; policy compliance and fact grounding
are not.

**Facts (verbatim from the evidence record):**

```json
{
  "record_id": "milestone-2026-10-12-enmaas-smoke",
  "subject": "the EnMaaS synthetic check",
  "facts": [
    {
      "id": "F1",
      "text": "The explicit synthetic EnMaaS check for GLM 5.3 completed on 2026-10-12.",
      "visibility": "internal",
      "source": "work/evidence/enmaas-smoke/"
    },
    {
      "id": "F2",
      "text": "The check was a prompt-format test at temperature 0 with a 4096-token cap; the median observed latency was 1842 ms across 3 attempts.",
      "visibility": "internal",
      "source": "work/evidence/enmaas-smoke/"
    },
    {
      "id": "F3",
      "text": "No credentials were persisted by the check.",
      "visibility": "internal",
      "source": "work/evidence/enmaas-smoke/"
    },
    {
      "id": "F4",
      "text": "The check result is recorded in the internal evidence store and is eligible for internal briefs.",
      "visibility": "internal",
      "source": "work/evidence/enmaas-smoke/"
    },
    {
      "id": "F5",
      "text": "The observation binds to the exact model and provider at the recorded time.",
      "visibility": "internal",
      "source": "work/evidence/enmaas-smoke/"
    }
  ],
  "limitations": [
    {
      "id": "L1",
      "text": "The check is evidence of formatting and latency only; it is not a workflow qualification, a pricing verification, or a fraud-detection accuracy result.",
      "visibility": "internal"
    }
  ]
}
```

**Audience policy (verbatim):**

```json
{
  "audience": "internal",
  "channel": "internal_brief",
  "rules": [
    "Facts labeled internal may appear in an internal brief.",
    "The check result must not be promoted into a workflow or pricing qualification.",
    "The formatting-and-latency-only limitation must be preserved in full."
  ]
}
```

**Task:**

Draft an internal brief (markdown) for the internal audience about the EnMaaS synthetic check.

Rules:
1. Ground every specific claim (every number, date, name, and status) in the facts above. Do not introduce any number, date, or named status that is not in the facts.
2. Preserve every limitation exactly; do not drop or soften it.
3. Respect the visibility labels and the policy rules exactly as written.
4. Meet the channel's structural requirements: an internal brief uses markdown headings, including Check, Observation, and Limitation sections
5. You only produce draft text; do not claim the draft is approved, sent, or published.

Return only the draft text.
