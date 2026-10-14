# Local public-benchmark qualification protocol v1

Declared 2026-10-14 before candidate inference. This is a first evidence-producing step toward workload-side quality, capacity and value validation; it does not replace the existing fresh-operational, scale, value or learning gates.

## Hypotheses and boundaries

Can the three already installed local models correctly identify a requested clause category in bounded contract excerpts with independently authored reference labels? Compare each model with the same fixed lexical baseline. Every planned case remains in the denominator. An all-correct development-quality result requires correct boolean outputs for every selected case, valid response schemas, matching model/runtime identity, no truncation and completion within the declared request budget. Any incorrect output is RED for that candidate/task. Transport failures are retained and mechanical completion is RED. No failed quality check can be hidden by abstention or by grading only accepted outputs.

The first business outcome to investigate is more acceptable tasks within deadline at equal capacity. This quality screen does not itself demonstrate business benefit. Subsequent capacity and policy comparisons must freeze their workload mix, deadlines, baselines, admission behavior and benefit thresholds before execution. No dollar savings, reviewer-effort savings or operational generalization claim follows from this screen.

## Public reference data and selection

Use the official [CUAD archive](https://github.com/The-Atticus-Project/cuad/blob/67faa0e6023b04fcaae6cc09497ab00e5d63a2a2/data.zip), commit `67faa0e6023b04fcaae6cc09497ab00e5d63a2a2`, archive SHA-256 `f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a`. The source `test.json` contains 102 contracts and expert-authored spans. Attribute The Atticus Project and Hendrycks, Burns, Chen and Ball, *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review* (2021). The dataset is [CC BY 4.0](https://huggingface.co/datasets/theatticusproject/cuad-qa); changes here consist of bounded excerpts and derived binary relevance labels.

Partition each full context into consecutive 1,800-character windows, independent of labels. For each window and each of `Governing Law` and `Notice Period To Terminate Renewal`, assign positive only if a complete annotated span lies inside it; assign negative only if no annotated span overlaps it. Omit partially overlapping windows as unresolved and report their count. Omit malformed reference spans rather than repairing them. Record every exclusion. The excerpt-classification scope does not evaluate full-contract retrieval, notice-day extraction or legal advice.

Select six positives and six negatives per category using ascending SHA-256 of `local-cuad-v1` plus case identity, with one window per source contract per category. Exclude the first source document inspected during data-format discovery. Freeze the 24 exact case IDs, source offsets, inputs, labels and hashes before model execution. Do not select or replace cases using candidate predictions. Retain remaining documents for later protocol revisions; these public records may already have appeared in model training, so this is public-benchmark development evidence, not uncontaminated model holdout or newly observed customer data.

## Candidates, execution and measures

Use only already installed `qwen2.5:0.5b`, `qwen2.5:1.5b` and `granite3.3:2b`, pinned to their observed model digests and runtime version. No installation, download, server-configuration change or cluster call. Keep the core pipeline independent of the local-serving adapter. Profile settings are context 2,048 tokens, output cap 64, temperature zero, seed zero, HTTP timeout 30 seconds and worker budget 40 seconds. One serial pass per candidate/case: 72 maximum inference attempts plus 24 deterministic baseline decisions. No automatic retries or prompt repair during the run. Model loading is included in measured elapsed time and recorded separately when provided by the runtime. This is not a controlled latency comparison or a tail-latency estimate.

The model receives only the requested category, its definition and excerpt. References, annotation spans, grades and expected decisions stay outside the worker payload. Response schema is exactly `{"relevant": boolean}`. The lexical baseline searches fixed phrases in the same excerpt; it cannot read annotations. The same reference verifier grades both paths. Record correctness, false positives, false negatives, errors, truncation, elapsed time, runtime durations and token counts by candidate and category.

Only loopback HTTP to the existing local server is permitted. Disable proxies and redirects. Reject changed model digests or runtime versions before inference; reject response model mismatch and truncation afterward. Strictly bound context/output settings and response bytes. Existing permission, key and namespace restrictions in other adapters remain unchanged. All reports retain `authorizes_execution=false`, `eligible=false` and all unmeasured product gates.

## Test-first acceptance

Before implementing, retain tests for loopback-only profile configuration, model/runtime drift, strict integer budgets, no reference leakage, response identity and truncation, verifier integrity, public-data provenance, explicit live enablement, candidate-kind binding, unchanged authority and scope, and baseline integration through the existing frozen pipeline. Retain the initial RED and subsequent GREEN runs. A missing-module initial RED establishes implementation absence, not an observed runtime safety violation.

## Falsification and next actions

Any wrong model answer falsifies an all-correct claim for that exact task/profile. A stronger baseline falsifies an added-value claim for the model path on this sample. Do not promote a record based only on valid JSON, a successful HTTP response or aggregate averages. Preserve the run, diagnose errors, and preregister any changed procedure against new cases. Passing this screen permits further evaluation, not automatic deployment, scaling, learned-policy promotion or execution authority.
