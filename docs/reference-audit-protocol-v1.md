# Public-reference audit protocol v1

## Question and scope

The proxy comparison exposed an annotation-location/task mismatch. The CUAD source contains both a short state-name answer in a party-incorporation description and a full governing-law clause elsewhere. Test the hypothesis that all 40 retained v1/v2 case windows reproduce their pinned source and the stated annotation-overlap rule. This is a structural audit, not independent semantic adjudication or a new model experiment. The known problematic case stays in the audit; all positive and negative cases are included regardless of any candidate result.

Before the full audit, freeze the two case files, this protocol and audit source hashes. Use the existing archive with SHA-256 `f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a` and its `test.json`. No candidate calls, new sampling, changed labels, retries, or regrading. The test-first synthetic fixtures are component checks, separate from the 40 public cases.

## Required checks

For every case, verify the archive, source document and unique category/question; exact excerpt offsets and text; type-safe reference and digest; original annotation text/offsets; full annotation containment; absence of partial overlaps; and exact agreement between recorded annotations, derived boolean and source. Missing, conflicting or altered inputs are RED structural failures. Every planned case remains in the output. Duplicate case identities or an untrusted archive refuse the audit as a whole.

Flag positive windows supported only by annotations shorter than four whitespace-separated words for review. This conservative inspection aid is declared before the complete audit and is not a semantic classifier: longer spans and negative windows still require review. Do not delete flagged cases or replace their labels. Any structural pass remains **AMBER for semantic reference integrity** until independent, task-specific adjudication is available.

Generate a review packet containing all 40 case IDs, task definitions, excerpts and input hashes. Omit frozen labels, annotation spans, candidate answers, scores, risk flags and cohort labels. Shuffle order deterministically using a declared audit seed. Case IDs permit binding to the retained evidence, so this is a reference-blind packet for a reviewer who does not inspect the linked results, not a claim of double blinding or authenticated reviewer independence. This agent has already seen the results and cannot supply an independent review by reviewing its own package.

## Software behavior and acceptance

Given a source-aligned public case with no independent semantic review, when a candidate matches its frozen label, record reference agreement but keep reference integrity AMBER and `development_screen_passed=false`. Preserve the reference-agreement result separately. A later reviewed reference contract requires its own version and evidence; do not add a boolean switch that makes an unreviewed legacy case qualified.

Retain test-first RED/GREEN for tampered inputs, forged annotations, wrong labels, partial overlaps, duplicate identities, incorrect archives, reference-blind packaging and the pipeline refusal above. Preserve the previous experiment artifacts at their original source revisions. Tests can establish these mechanical behaviors; they cannot establish label truth, fresh workload quality, scale, value, transfer or execution authority.
