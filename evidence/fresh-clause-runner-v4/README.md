# Fresh runner v4: repurposed cohort qualification controls

The [declared protocol](../../docs/fresh-clause-qualification-protocol-v4.md) and the recorded [owner decision](../clause-reference-v4/owner-decision.json) repurpose the reserved v3 confirmation cohort as the v4 fresh qualification cohort, after remaining archive capacity was found insufficient for a new balanced cohort. The failed v3 qualification remains RED and is neither bypassed nor regraded; no confirmation reserve remains after this repurposing.

The initial implementation copied the v3 runner. The [initial 15 checks](component-red.txt) produced two behavioral failures and twelve interface errors against the copied module—single-stage semantics, repurposed-cohort binding and the v14 development prerequisite did not exist in the copy. The initial code, tests and protocol remain retained byte for byte.

The implemented runner reconstructs the complete v14 development pass—its summary, both audits, consumed claim and exact-head CI—before any preparation, verifies the v3 qualification remains RED as retained context, and binds the repurposed cohort by adoption, approval and repurposing-decision digests. Only the qualification stage exists; there is no confirmation stage and no prior-stage binding. The [final 15 checks pass](component-green.txt) and the [full repository suite](repository-tests.txt) passes 721 tests.

The freeze, permanent cohort claim and single live attempt are not yet consumed. Successful exact-head CI is required before dispatch. A passing attempt closes only this fresh qualification gate for the v14 candidate on this cohort; it establishes no scale, value, transfer or production claim, and grants no execution authority.
