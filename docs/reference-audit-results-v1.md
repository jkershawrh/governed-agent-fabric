# Source audit and reference-review boundary

All **40 retained public cases** reproduce the pinned source text, offsets, original annotations and declared overlap-to-label rule. There are **zero structural mismatches**. This establishes that the observed concern is not an accidental excerpt or label copy error: the existing derivation permits a short answer location to stand in for a clause-presence reference.

The [protocol](reference-audit-protocol-v1.md) and [pre-run freeze](../evidence/reference-audit-v1/pre-run-freeze.json) were recorded before the full audit. The [report](../evidence/reference-audit-v1/audit/report.json) contains every case and its input/reference bindings. Both categories have 20 cases; the sample spans 35 source contracts. There were **zero model calls**, no new sampling, and no label or historical score changes. The audit exits 3 for AMBER reference integrity despite GREEN structural alignment.

## What remains unresolved

One positive case, `CUAD-09b2d741e5d3fffd`, is supported only by a short annotation. It is the same source-location concern found after the proxy run. The source separately annotates the full governing-law clause outside the case window. The audit's short-span flag is an inspection aid, not a semantic verdict. The other 39 cases still need review, including negative cases and cases where every method agreed. A longer annotation does not prove an applicable reference, and absence of an annotation is not automatically evidence of semantic absence.

**Reference integrity remains AMBER for all 40 cases.** The [review packet](../evidence/reference-audit-v1/audit/review-packet.json) presents their definitions and excerpts in a deterministic mixed order, with expected labels, annotation spans, model answers and risk flags removed. Input hashes bind any later review to exactly what the candidate saw. It contains no completed review. A reviewer should assess the task definition using only the supplied excerpt, record relevant/irrelevant/unresolved and supporting text or an absence rationale, and identify the review method and provenance. Reviewer independence cannot be established by a field or hash alone.

The packet supports a reviewer who does not inspect the results or audit findings. It is not double blind: case IDs can be linked to historical files. This agent has seen the candidate outputs and therefore has not declared its own interpretation to be independent adjudication. Independent model review, if used, must be described as model-based and cannot be presented as human legal validation.

## Corrected pipeline behavior

The legacy `public-cuad-relevance-v1` verifier measures agreement with frozen derived references. Current pipeline output now includes a separate `reference_integrity=AMBER` gate and a `reference_agreement_screen_passed` field. For this unreviewed verifier, `development_screen_passed` remains false even when every answer matches. Candidate quality disagreements remain RED. Existing reports stay unchanged at their recorded source revisions, including the proxy experiment's 38/40 score and additional-cohort 16/16 agreement result.

This closes a software reporting gap without claiming that the evaluation data are now qualified. A future reviewed-reference verifier needs a new explicit contract and actual review evidence. There is no switch to promote the legacy references merely by asserting that they were reviewed.

## Verification and next work

All **259 local tests pass**, including 11 new audit and pipeline checks. The retained [initial RED](../evidence/reference-audit-v1/tdd-red.json) proves the new module was absent. The later [pipeline RED](../evidence/reference-audit-v1/tdd-screen-red.json) shows that the existing runner lacked the reference-integrity gate while the audit checks already passed. The [GREEN record](../evidence/reference-audit-v1/tdd-green.json) binds the same test-source hash; the [full output](../evidence/reference-audit-v1/full-tests.txt) preserves the regression result.

The tests cover wrong archive identity, altered excerpts, missing source/question, forged annotations, recomputed wrong labels, partial overlap, duplicate identities, complete audit denominators, reference-blind review packaging and refusal to pass an unreviewed development screen. These are component and observable-behavior checks under the frozen audit contract. They do not establish semantic truth or recover historical test-first provenance.

A subsequent [source-byte integrity check](reference-audit-source-bytes.md) exposed and fixed a file-replacement race in the new reader. The audit now parses the exact bytes whose hash it verified. The controlled replacement test failed before the fix and passed afterward; the complete suite now has **260 passing tests**. The [retained follow-up](../evidence/reference-audit-v1/source-bytes-hardening/summary.json) includes a new freeze and repeat audit: all 40 structural rows and the complete review packet are unchanged. The first audit remains available at commit `80c9b4d`, whose source matches its original freeze.

Dataset provenance and CC BY 4.0 attribution are retained in the [original public-data protocol](local-benchmark-protocol-v1.md).

Next: complete independent reference review; retain disputes and unresolved cases; version any correction while preserving the original run. Freeze independently reviewed, unused cases before another confirmatory candidate evaluation. Qwen deployment is proceeding separately and has not been accessed or evaluated here. Fresh workload quality, scale/recovery, business value, learning transfer and production eligibility remain unproved.
