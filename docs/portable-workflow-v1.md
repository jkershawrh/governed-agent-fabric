# Portable document qualification pilot v1

Historical v1 protocol. Its [live result is RED](portable-workflow-v1-results.md); use the pinned revisions in that result to reproduce the historical implementation. The current runner implements the separately versioned [v2 workflow](portable-workflow-v2.md).

This iteration measures one bounded document workflow and exports evidence through `workload-capability/v1`. The separate Workload-Side Inference repository verifies the signature, measurements and scope before selection and independently checks the answer. No application host is contacted or required. The existing application-specific records and old results remain unchanged.

The [prospective protocol](../contracts/portable-document-pilot-v1.json), [procedure](../contracts/document-intake-procedure-v1.json), [authored cases](../contracts/document-intake-cases-v1.json) and [record schema](../contracts/workload-capability-v1.schema.json) are versioned inputs. The workflow is intake → classify/extract → verify → accepted or review. It uses a small purchase-order field grammar with explicit duplicate/missing/invalid-field rules. All documents are fictional; no production data is accessed.

## Experiment and acceptance

Measure all 12 qualification cases once at each of two client in-flight levels, 1 and 2: 24 model calls total, no retries. Every response must match its declared reference and the independent field grammar within 30 seconds. The deterministic parser runs on the same cases as a baseline. Every attempted case, including errors and rejected answers, remains in the denominator. Cases are not dropped to make a load point pass.

The consumer may subsequently execute the 12 separate authored documents at concurrency 1, with at most 12 model calls. It must complete all 12 correctly within a 35-second end-to-end deadline and retain explicit accepted/review dispositions. This stage is an engineering execution cohort fresh to the target model, not independently labeled population-quality confirmation. A failed qualification blocks that live execution stage. No response repair, fallback or retry is permitted by this version.

Both repositories keep their generic components independent of the document adapter. Provider addresses, model identifiers and reported runtime fingerprints belong in the runtime profile; hardware identity remains unverified. Measurements describe observed client in-flight load, not physical model parallelism, available fleet capacity or a hardware sizing recommendation.

## Evidence boundary

The record is signed by an Ed25519 issuer whose [public key is pinned prospectively](../contracts/portable-pilot-issuer-v1.json). The private signer and provider credential remain outside Git. Canonical JSON uses UTF-8, sorted keys, compact separators and finite numbers. The signature binds the record; the record binds the full measurement receipt and protocol. The receipt contains case/reference/input digests, measured timing and batch overlap, full denominators, configuration, and source/freeze lineage. Validity is 24 hours. A signature identifies the pinned issuer; it does not establish independent truth or authority.

Consumer admission recomputes the receipt's denominator, quality and exact load points and rejects unknown issuers, changed bytes, expiry, revocation, incomplete measurements and authority claims. The consumer code does not import Fabric code. Its existing synthetic contract remains unchanged. Shared JSON documents are pinned copies with a compatibility check, not a runtime package dependency.

## Run

Install the pinned requirements and pass the local suite. Configure the existing isolated worker for the coding-runner tests; it is not used to execute document responses. Commit the source and the frozen protocol before measurement.

```sh
.venv/bin/python portable_workflow.py freeze \
  --connection /private/runtime/connection.json \
  --freeze evidence/portable-workflow-v1/freeze.json
# Commit the unchanged freeze before the one allowed live attempt.
.venv/bin/python portable_workflow.py run \
  --connection /private/runtime/connection.json \
  --freeze evidence/portable-workflow-v1/freeze.json \
  --output evidence/portable-workflow-v1/qualification \
  --signing-key /private/runtime/pilot-signer.bin --enable-inference
```

The runtime connection contains `id`, `api_base`, `model`, `system_fingerprint` and `api_key_file`. The current adapter uses HTTPS chat completions, normal certificate verification, no redirects or environment proxies, bounded request/response size and reported identity checks. Credentials are read from an owner-private regular file and never serialized into evidence. A permanent claim keyed by the freeze digest prevents a second attempt merely by choosing another output path. The producer checks source bytes against committed files before and after measurement.

A completed packet stays in the output directory. It is not automatically imported into any application. The consumer must explicitly supply its independently pinned issuer key, its task/procedure and the exact profile. The [consumer protocol](https://github.com/jkershawrh/sdavl-inference-pool/blob/main/docs/portable-workflow-v1.md) describes the separate execution step.

## Interpretation

The [component evidence](../evidence/portable-workflow-v1/) distinguishes tests and fabricated contract fixtures from real measurements. Initial new-module RED evidence establishes interface absence only; later negative controls check the actual behavior. No historical model scores or labels are rewritten.

A pass would establish assisted onboarding for one exact workflow, plus measured client-load points and an auditable boundary between two repositories. Broad quality, GPU/CPU identity, provider capacity/recovery, monetary cost, hardware sizing, general workflow graphs, business advantage, learning transfer and production eligibility remain unknown. The deterministic parser may already suffice for this grammar; inference must earn its business justification separately.
