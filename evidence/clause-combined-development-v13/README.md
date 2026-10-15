# Combined development v13: prospective evidence

The [declared protocol](../../docs/clause-combined-development-v13.md) combines unchanged v12 messages with the separate monthly-scope checker. It retains all 73 proposed cases, all references and the 65 historical outcomes, including the one incorrect final decision. It requires 73/73 final correctness, zero harmful changes and preservation of every historically correct outcome.

The initial implementation copied the old v12 worker and v11 caller into new modules. The [initial 38 checks](component-red.txt) produced ten behavioral failures and ten missing-interface/fixture errors; the errors are not behavioral TDD evidence. The initial code, tests and protocol remain retained byte for byte.

The [first combined implementation](component-first-implementation.txt) produced fifteen fixture identity errors: the historical receipts retained their public alias/fingerprint while the runner fixture used a dummy identity. The fixture was corrected to use the retained public identity with a non-routable example destination and a mocked destination-equality guard. No live guard was relaxed. All [38 checks then passed](component-fixture-corrected.txt).

An additional [receipt-type test failed](receipt-type-red.txt): Python equality allowed an integer zero to stand in for a Boolean false in a reconstructed checker result. The separately retained pre-fix worker and test bytes document this failure. The new worker now compares the complete checker result using canonical JSON, preserving exact types. Old frozen validators are unchanged.

The [final 45 component checks](component-final.txt) cover the new request/checker/receipt path, complete source-bound cases and history, safe failures, timeout, wrong/relabeled receipts, exact JSON types, fixed denominators and regression vetoes, competing permanent claims, source rechecks, complete mocked 73-slot dispatch and pacing, midrun mechanical stop, interruption before a journal row and audit tampering. All 73 synthetic response fixtures round-trip through the parent within the existing event-size limit. These are engineering checks, not model-quality results.

The [repository regression record](repository-validation.json) binds sources before and after the full suite. The [pre-run matrix](pre-run-validation.json) separates engineering evidence from live mechanics and quality, which are unrun at this snapshot. The [pre-run freeze](pre-run-freeze.json) binds the exact messages, inputs, references, history, runtime profile, sources and unchanged execution bounds. Private destination and credentials are excluded.

Successful exact-head CI is required before dispatch. A permanent shared claim consumes the whole study before its first worker; an interruption, another directory or a new freeze does not permit retry. Results belong in a later artifact. The failed v11 stage, v12 prompt-only counterexample and reserved confirmation status remain unchanged. No development result establishes fresh quality, scale, value, transfer or execution authority.

## Completed result

The single attempt subsequently [passed its complete development gate](../../docs/clause-combined-results-v13.md) at 73/73 final decisions, with 62/73 raw and 50/73 baseline decisions correct. There were 57 correct automatic decisions, sixteen correct reviews and eleven beneficial referrals to review, with zero harmful changes or historical correct-outcome regressions. Both audits matched the original summary, all trial rows and access claim; all 97 frozen sources remained unchanged. The [post-run matrix](results/post-run-matrix.json) retains every missing product gate and historical failure. The preparation evidence above remains its original pre-access snapshot.
