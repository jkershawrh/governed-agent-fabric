# Fresh qualification v4: complete 37/40 failure and diagnosis

The [fresh v4 qualification](fresh-clause-qualification-protocol-v4.md) on the owner-repurposed confirmation cohort finished at **37/40 final decisions correct**, versus **39/40 raw model decisions** and **34/40 baseline decisions**. All forty model calls and forty baselines completed, with zero retries, unrun slots or mechanical stops. The fixed requirement was 40/40, so the stage failed and remains RED. There were 35 correct automatic decisions and two correct reviews, one unnecessary review and two incorrect automatic acceptances. The complete result, journal and claim are retained.

The [bound diagnosis](../evidence/fresh-clause-qualification-v4/results/failure-diagnosis.json) classifies all three failures. None is caused by the renewal-scope v2 layer: it fired exactly once on this cohort—the post-initial-continuation support—and that firing was correct. Reconstructing the unchanged v13 checker on the same responses shows v13 would have scored **36/40**: the renewal-scope layer prevented one would-be harmful downgrade in addition to the two v3-failure corrections established offline. All three v4 failures are identical under v13 and v14, and are pre-existing boundaries of the older grammar layers exposed for the first time by this cohort:

- A termination notice conditioned on automatic renewal was accepted as relevant by the old positive-support grammar, while the adopted reference requires review (raw model error passed through).
- A non-renewal notice expressed in verb form—"notifies … of its election not to renew"—is not anchored by the old notice vocabulary, leaving a correct literal fact unbound.
- A calendar-date cancellation fact—"October 1"—is refused by the amount-and-unit literal-fact grammar.

The next separately versioned repair targets these older layers; no reference, historical score or threshold changed. Both audits reproduced the summary, all forty trial rows and the claim byte for byte, with all 132 frozen sources unchanged. The run took 25 minutes 39 seconds with a minimum 31.6-second completion gap and zero mechanical failures.

This cohort is now consumed and development-exposed; the owner decision that repurposed it means **no fresh confirmation reserve remains**. Any later fresh evaluation requires new source capacity and its own preregistered protocol. The consumer's fresh-quality gate stays RED, and no capability is exported or admitted. Connected scale and recovery, measured business value and independent learning transfer remain AMBER.
