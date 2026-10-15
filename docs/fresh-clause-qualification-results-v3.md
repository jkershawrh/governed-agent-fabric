# Fresh qualification v3: complete result RED at 38/40

The unchanged v13 candidate completed all forty qualification requests and forty lexical baseline decisions. It produced **38/40 correct final decisions**, **38/40 correct raw decisions** and **36/40 correct baseline decisions** under the owner-adopted v3 references. The preregistered requirement was forty correct final decisions and all eighty decisions complete. The quality gate failed. Confirmation remains unrun and blocked by that prerequisite.

There were 36 correct automatic decisions, two correct referrals to review, one unnecessary review and one incorrect automatic acceptance. The checker corrected one raw error and introduced one final-decision error. Governing-law classification was 20/20; renewal-notice classification was 18/20. These are observations on this cohort. The earlier v2 34/40 result used different cases and remains unchanged; the two scores are not a controlled estimate of improvement.

## Complete evidence and controls

The [frozen protocol](fresh-reference-protocol-v3.md), [runner controls](fresh-clause-runner-v3.md) and [adopted references](reference-adoption-results-v3.md) preceded candidate access. Freeze commit `210c94e9b10cb40cf30e613d346c6f234e845cf3` passed [exact-head CI](https://github.com/jkershawrh/governed-agent-fabric/actions/runs/38804966359). Seventeen component checks and 643 repository tests passed before the attempt.

All forty requests completed, with zero retries, unrun slots or mechanical stops. All forty baseline outcomes and every planned case remain in the [complete metrics](../evidence/fresh-clause-qualification-v3/results/metrics.json). The run lasted 1,587.013 seconds; completed worker durations ranged from 3.970 to 15.173 seconds, with at least 32.237 seconds between completion and the next request. Completed responses reported 56,761 tokens. These observations do not establish physical hardware, exclusive capacity, service scale or business savings.

Two fresh audit processes reproduced the summary, every trial row and the consumed access claim byte for byte. All 140 frozen source files remained unchanged. See the [integrity record](../evidence/fresh-clause-qualification-v3/results/integrity-check.json), [summary](../evidence/fresh-clause-qualification-v3/results/summary.json), [trials](../evidence/fresh-clause-qualification-v3/results/trials.jsonl) and [post-run matrix](../evidence/fresh-clause-qualification-v3/results/post-run-matrix.json). A terminal return code of 2 records the failed quality threshold; it is not a mechanical failure or permission to retry.

## What failed

The [bound diagnosis](../evidence/fresh-clause-qualification-v3/results/failure-diagnosis.json) preserves the original decisions and adopted review rationale:

- **Post-initial-term continuation — `CUAD-e0a6a19477308184`.** The source identifies a fifteen-year term, continuation thereafter and thirty calendar days' termination notice. The adopted reference and raw model both say relevant. The checker returns `needs_review` with `source_relationship_missing`. Its separately added continuation grammar covers a specific initial-to-monthly pattern, not this visible continuation form. This is the one harmful checker change.
- **Conflicting renewal mechanism — `CUAD-214d00ab46f0693e`.** The source describes mutual written agreement, a thirty-day notice from a party wishing to renew, and automatic renewal when that notice is absent. The adopted review marks the mechanism unresolved. Both raw and checked decisions say relevant; the checker accepts a local positive relationship without resolving the conflicting surrounding instructions. This is the incorrect automatic acceptance.
- **Preserve the successful review — `CUAD-f4bdeddb58a31d49`.** The source uses “such period” after both an initial twenty-four-month term and an additional half-year. Its notice deadline has an ambiguous antecedent under the adopted review. The checker correctly changes the raw relevant answer to `needs_review`. A broader continuation repair must preserve this boundary.

These are post-run diagnoses from the frozen responses, source text, checker implementation and existing review judgments. No labels, candidate code or historical scores were changed. Owner adoption establishes the experiment's model-review reference policy, not independent human legal truth.

## Next development boundary

Preserve this complete RED result. This qualification cohort is now exposed development evidence and cannot be presented as fresh again. Keep the reserved confirmation cohort outside tuning and do not use it to bypass the failed prerequisite.

A separately versioned development proposal should test explicit continuation after an identified initial term and conflicting renewal instructions, with positive, negative and ambiguous authored contrasts declared before implementation. It must preserve every previously correct outcome, including the successful ambiguous-period referral above, and reconstruct the complete historical evidence. An offline repair or exposed replay cannot pass fresh quality; a later candidate needs a separately preregistered fresh evaluation.

The four product gates remain AMBER: fresh independent quality, connected scale/recovery, measured business value and independent learning transfer. No capability is exported or admitted, no memory is automatically promoted, and no RHPDS/StarGate production-data collection or action is authorized by this result.
