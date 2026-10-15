# Qwen3 development comparison: results

Qwen3 completed all **40** original exposed-case requests and matched all **38 resolved independent model-review judgments**. Two reference judgments remain unresolved and unscored. The unchanged lexical baseline matched 36 resolved judgments, disagreed on two and had the same two unresolved references. This supports the frozen development hypothesis and makes Qwen a candidate for fresh qualification; it is not an all-case semantic quality pass.

## Complete outcomes

The original 24-case cohort gave Qwen 22 resolved-review matches and two unresolved references. The additional 16 gave 16 resolved-review matches. There were no resolved-review disagreements, invalid outputs, timeouts, identity changes, retries or unrun cases. All 40 lexical decisions were also retained and are identical to the previous comparison's baseline outputs.

Against the original annotation-derived labels, Qwen scored **39/40** (23/24 plus 16/16) and the baseline also scored **39/40** (24/24 plus 15/16). That metric remains unchanged and misses an important distinction: the blind reviewer rejected the incorporation-address label that the lexical baseline accepted. Qwen agreed with the reviewer on that case and also recognized the renewal-notice clause the lexical baseline missed. The original all-correct annotation criterion still fails; neither its label nor any historical score was rewritten.

The baseline's two resolved-review disagreements are `CUAD-09b2d741e5d3fffd` (incorporation language versus governing law) and `CUAD-99e756059c4acaab` (renewal wording using “notifies”). Qwen matched the review on both. This is diagnostic comparison against model-based review, not human legal validation or adopted semantic ground truth.

## Runtime observations

The exact alias was `qwen3-4b-instruct-2507-cpu`, with reported fingerprint `b11610-091b6a7fc`. All responses matched both. Observed model-worker time was 4.544 seconds median, 6.573 seconds nearest-rank p95 and 7.478 seconds maximum. Total worker time was 190.904 seconds. These are 40 completed serial observations including client/worker overhead, not latency under load or an SLO guarantee.

Reported usage totaled **30,353 prompt tokens and 240 completion tokens**, with no missing total-usage records. The largest request reported 958 total tokens, within the owner's configured 4,096-token context. Pacing imposed at least 31 seconds after completion; the minimum observed model-trial gap was 31.180 seconds. No concurrent or scale experiment was performed. Pacing time must not be used as measured inference latency, throughput or business benefit.

The owner's retained configuration specifies four CPU threads, one inference slot, zero GPU layers, a four-CPU limit and a 12 GiB memory limit. Its CPU image and declared Q4_K_M artifact digest are retained as handoff evidence. This task did not independently observe live hardware, resource consumption, weight-to-runtime binding or exclusive capacity. Comparing these observations with a different model/runtime cannot isolate a parameter-count effect or establish equal-cost superiority.

## Evidence and remaining gates

The protocol and all plans were committed at `d327d8833517f1a1679aed1e7153c58e10d96faf` before candidate calls. Six new component checks and the full **282-test** suite passed; the freeze revision's CI passed. The final audit checked all 80 planned decisions against frozen case, profile, source and output bindings, matched them to their original journals and confirmed both fresh cohorts retain their prior hashes and have no cases in this run.

The bounded development hypothesis is supported. Reference integrity remains **AMBER** because references have not been adopted under a new verifier and two old-case judgments remain unresolved. All operational eligibility and authority flags remain false. Fresh quality, connected scale/recovery, measured business value and independent learning transfer remain unproved. The original notice-day extraction task is distinct and does not inherit this classification result.

The next concrete choice is the [inactive uncertainty-aware proposal](uncertainty-aware-clause-proposal-v1.md): explicitly distinguish relevant, irrelevant and needs-review decisions, retain all cases, and count a correct review request separately from a completed business task. Alternatively, the binary task can wait for human adjudication. Neither direction has been silently applied. The separate historical selector TDD exception decision also remains open. RHPDS through StarGate stays a later gated stage.

See the [frozen protocol](qwen-development-protocol-v1.md), [summary and every case diagnostic](../evidence/qwen-development-v1/results/summary.json), [all 80 trials](../evidence/qwen-development-v1/results/trials.jsonl), [evidence reproduction guide](../evidence/qwen-development-v1/README.md) and [configuration handoff scope](../evidence/qwen-development-v1/owner-configuration.json).
