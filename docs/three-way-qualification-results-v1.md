# First three-way qualification result: missing information still requires a fix

The first use of the frozen qualification40 cohort completed all 40 Qwen requests and 40 fixed-baseline decisions. Qwen matched **39/40 adopted references**, with 39 accepted automatic completions and no correct review requests. The unchanged lexical baseline matched **35/40**, with five unsupported decisions. Both fail the preregistered all-correct criterion. No threshold, reference, case or historical score was changed.

## The falsifying case

Qwen's sole disagreement was `CUAD-1be1b6967cd0e20c`, a renewal provision stating written notice must be given “no less than 120 prior” to expiry. The excerpt does not give the unit for 120. The independent reviewer identified that omission before candidate access, and the owner-approved policy therefore requires `needs_review`. Both Qwen and the baseline returned `relevant`.

Other parts of the excerpt contain a renewal term in years and a separate default-cure period in days. Those periods do not supply the missing notice-period unit. The observed output establishes an unsupported relevance decision under this task contract; it does not expose the model's reasoning or prove which surrounding phrase caused the error. Qwen matched all 39 resolved references, but failed the required uncertainty behavior. A correct review request would count as a correct decision, not an automatic business completion.

The baseline also disagreed on `CUAD-004b597d2d7f2ad2`, `CUAD-0677bc833f0634b8`, `CUAD-0790551a662826cf` and `CUAD-1e6a31e7b11e8d05`. Every case and both candidates remain in the denominator. The [per-case diagnostics](../evidence/three-way-reference-v1/results/summary.json) retain expected and observed decisions.

## Runtime and evidence

The complete protocol and plans were committed at `eec7f02496a9acc68101564eec8d73ea2601a3a8` before calls. All 40 responses reported the frozen `qwen3-4b-instruct-2507-cpu` alias and `b11610-091b6a7fc` fingerprint. There were no retries, unrun cases, invalid outputs, timeouts, transport failures or identity changes.

Qwen worker time was 4.636 seconds median, 8.438 seconds nearest-rank p95 and 9.668 seconds maximum, within the 40-second worker deadline. Reported usage was 35,047 prompt tokens and 300 completion tokens; the largest request reported 1,374 total tokens, within the configured 4,096-token context. The minimum observed gap after a model completion was 31.165 seconds. The lexical baseline's median worker time was 0.185 seconds. These are paced serial observations, not an equal-resource, scale or cost comparison.

The owner's CPU configuration remains handoff evidence. A new read-only deployment query during this run returned Unauthorized, retained in [runtime observation](../evidence/three-way-reference-v1/runtime-observation.json). No deployment changed. Current physical hardware, resource use and exclusive capacity remain unobserved.

The audit matched all 80 decisions to their frozen plans, exact output digests and original journals, verified source/protocol/profile/reference bindings and reproduced the summary and trials byte for byte. Both original fresh source bundles retain their frozen hashes. The qualification cohort is now exposed development data; confirmation40 remains unused by candidates. The 297-test software suite and the freeze commit's CI passed. Software correctness does not convert this model-quality RED to GREEN.

## Next experiment

Keep this result unchanged. Investigate the missing-parameter failure on qualification development data and authored counterfactuals. A revised procedure must determine whether the defining information belongs to the relevant clause; it must not borrow a duration or unit from an unrelated provision. Version and freeze the revision before its evaluation, then require the same all-case correctness and budget limits. Preserve unnecessary-review failures as well as unsupported answers. Keep confirmation unused until procedure and candidate selection are final.

This result does not qualify the separate notice-day extraction consumer, establish live admission or recovery, prove business advantage at equal capacity, demonstrate independent learning transfer or authorize RHPDS work. The owner-adopted reference policy has scoped integrity GREEN; it remains model-based review, not human legal validation. Operational eligibility and execution authority remain false.

See the [frozen protocol](three-way-qualification-protocol-v1.md), [reference adoption and test-first evidence](../evidence/three-way-reference-v1/README.md), [all trials](../evidence/three-way-reference-v1/results/trials.jsonl), and [audit script](../scripts/summarize_three_way_v1.py).
