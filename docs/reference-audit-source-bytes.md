# Verified archive bytes follow-up

The first audit was retained at commit `80c9b4d`. Review identified a source-binding race: hashing a file and reopening its path could read different bytes if the file were replaced between those operations. No replacement was observed in the public-data audit. This is a software integrity gap in the promised pinned-source contract, separate from semantic label validity.

Before implementation, add a test that replaces a temporary source archive immediately after its bytes are read for hash verification. The audit must use the verified bytes, never the replacement. Preserve the observed RED, fix the reader to parse its verified in-memory byte snapshot, and retain GREEN with the same test-source hash. Run the complete suite and repeat the unchanged 40-case structural audit under a new freeze. Preserve the first audit and all historical quality scores.

Acceptance: the controlled file replacement cannot change the verified source; all regression tests pass; the repeat retains all 40 cases and their original source-alignment results. Semantic reference integrity remains AMBER. There are no model calls, label changes, new samples or claims of independent review.
