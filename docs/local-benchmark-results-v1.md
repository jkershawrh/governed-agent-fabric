# Local public-benchmark results v1

Later source review identified a suspected reference-location/task mismatch in one original governing-law case. These historical frozen scores are unchanged; see the [proxy experiment's reference-integrity finding](proxy-benchmark-results-v1.md#reference-problem-discovered-after-the-run) before interpreting them as semantic accuracy.

Recorded 2026-10-14 against the [preregistered protocol](local-benchmark-protocol-v1.md). The retained [summary](../evidence/local-benchmark-v1/summary.json), [complete trial report](../evidence/local-benchmark-v1/live/report.json) and [frozen bundle](../evidence/local-benchmark-v1/frozen-bundle.json) bind inputs, labels, source and model profiles.

## Result and decision

All 72 model requests completed, but **none of the three model profiles passed either task's all-correct quality criterion**. Qwen 0.5B scored 12/24, Qwen 1.5B 12/24 and Granite 2B 14/24. The fixed lexical baseline scored 24/24 on the same excerpts. This falsifies an all-correct claim for these exact model/procedure configurations and provides no evidence of added model value over this baseline. Do not export these models as passing qualifications or route workload traffic to them based on successful execution alone.

The two balanced categories each contain six positive and six negative excerpts:

- Governing Law: lexical baseline 12/12; Qwen 0.5B 6/12; Qwen 1.5B 7/12; Granite 2B 7/12.
- Notice Period To Terminate Renewal: lexical baseline 12/12; Qwen 0.5B 6/12; Qwen 1.5B 5/12; Granite 2B 7/12.

All 96 planned decisions are retained, including 24 baseline decisions. There were no automatic retries, downloads, cluster calls or tool actions. Worker elapsed times totaled about 3.1 seconds for the baseline, 14.0 for Qwen 0.5B, 26.4 for Qwen 1.5B and 46.7 for Granite. These sums include worker startup and model loading and come from serial model blocks; they are not a controlled throughput comparison or business-value estimate. Post-run local inventory reported all three loaded profiles using the GPU backend, so these measurements are not CPU qualification.

## Evidence quality and limitations

The source is the official pinned CUAD archive with expert-authored annotation spans. Windows were formed independently of labels; the frozen selection kept one window per contract/category, balanced the classes and excluded 18 partially overlapping windows. The data-format inspection document was also excluded. No invalid span groups were encountered. Labels and provenance stayed outside model worker payloads. The public data may have appeared in model training; no fresh customer, independent operational holdout or generalization claim is made.

The all-correct lexical result qualifies only this sample. The task is bounded clause-category recognition, not full-contract review, notice-day extraction or legal interpretation. Model names describe the installed tags; the manifest retains exact digests and runtime settings. The local client/server boundary is trusted and unsigned; runtime/model metadata are not independent attestation. No candidate is operationally eligible and no report grants execution authority.

## Software validation and next work

All **226 local tests pass**, including 13 new tests for the local adapter, reference separation, identity and truncation checks, strict budgets, provenance, explicit enablement and baseline integration. The initial missing-module RED and subsequent GREEN evidence are in `evidence/local-benchmark-v1/`; they do not repair the original workload selector's missing TDD history.

Preserve this failed model screen. Investigate procedure/context or stronger-profile alternatives on development data, then preregister confirmation on untouched contracts. Keep the fixed lexical baseline in all comparisons. Qualify acceptable task outcomes before attempting capacity or value comparisons; measuring fast wrong answers cannot close those gates. Workload-Side Inference still needs measured-capability consumption, actual dispatch/admission, fresh-case learning evaluation and the chosen accepted-work-within-deadline value experiment.
