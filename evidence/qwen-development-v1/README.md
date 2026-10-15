# Qwen3 exposed development comparison v1

The protocol, runner, six component tests, complete 282-test regression result and all 40 case plans were frozen and pushed at `d327d8833517f1a1679aed1e7153c58e10d96faf` before public-case requests began. Its CI passed. The initial RED is retained as a missing-module failure before runner implementation; it is not fabricated evidence about pre-existing code.

The [protocol](../../docs/qwen-development-protocol-v1.md) declares 40 Qwen requests and 40 unchanged lexical-baseline decisions, using the original 24 plus 16 exposed cases. It fixes identity, prompts, schema, budgets, completion-based pacing, stop rules and full denominators. Source and profile bindings are retained in `pre-run-freeze.json`; destination-bearing frozen bundles and credential references stay in the private local run directory. The core workload pipeline and proxy adapter were reused unchanged.

`owner-configuration.json` records a sanitized inspection of the deployment owner's desired configuration, with its original artifact digest. It supports the reported CPU/pilot settings, not a fresh cluster observation, authenticated producer identity, physical-resource measurement or hardware attestation.

`results/summary.json` and `results/trials.jsonl` retain the completed comparison and any unrun rows through explicit planned denominators. Original annotation agreement and independent model-review agreement are different measures. The two unresolved references remain visible. Neither measure constitutes fresh all-case semantic qualification, and no old candidate score or reference was rewritten.

Audit a retained local run into a new directory, without inference:

```sh
python evidence/qwen-development-v1/summarize.py --local-dir /path/to/retained-private-run --output-dir work/new-qwen-audit
```

The analysis checks every row against its frozen plan, inputs, profile, source, exact output digest and original pipeline grade; checks aggregation against the original journals; and preserves 80 planned baseline/model decisions. The private run's per-case folders include destination-bearing frozen bundles and must not be copied into Git. `summarize.py` is analysis of retained outputs, not an independently authenticated verifier or a new live experiment.

The optional proposed three-way task is documented separately in [the inactive uncertainty proposal](../../docs/uncertainty-aware-clause-proposal-v1.md). It is not used by this comparison and does not revise its acceptance criteria.
