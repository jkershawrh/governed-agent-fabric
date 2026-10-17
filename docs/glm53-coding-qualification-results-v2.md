# GLM 5.3 coding qualification — v2 results (gates failed by a broken judge)

The v2 run completed all 30 cases under the source-in-context interface
(run-20261017T043440Z, retained in full): **26 accepted, 4 failed, 0
critical** against gates of 27 accepted and 0 critical.

## The four failures

Three (018, 020, 029) were **judge defects, not model failures**. The minimal
schema validator embedded in those cases' frozen test files mapped only
`object`, `array` and `string` — the three cases are the only ones whose
schemas use `"type": "integer"`, and the validator raised `KeyError:
'integer'` the moment it walked into any valid document. (At baseline the
required-field check fails first, so the RED verification never reached the
gap.) No model could ever pass these cases. The model's v2 fixes were
verified correct: each applied workspace, re-validated with the corrected
validator — and later against the fixed judges — produces a document that
satisfies its schema exactly (`export/v1`, the `debug` field removed,
`currency.upper()` matching the enum).

One (009) was a **transport timeout**: no model response arrived within the
300-second per-case budget including transport. Counted as a failure in the
denominator exactly as the protocol declares; the gateway had a slow stretch
there (case 007 completed at 261s).

## Effective measurement

Of the 29 cases that received model outcomes, **all 29 were completed
correctly with zero critical failures** — the model never broke a prior test
with the source in context, in contrast to v1's blind-reconstruction
criticals. p95 model latency 47.4s; slowest case 261s.

## Conclusion

The v2 gates were applied to the frozen cases exactly as declared and the run
is recorded as failed. The failure is attributable to the measurement
instrument, not the model: three cases were unpassable by construction.
Per the protocol's own rule, this motivates protocol v3
([contract](../contracts/glm53-coding-qualification-protocol-v3.json)): the
three judges gain the missing `integer` mapping (corpus re-frozen with new
digests; tasks, prompts, verifiers, gates and all other cases byte-identical),
the interface and strict transport rule are unchanged, and the run is
repeated. The v2 artifacts, including the verification of the three correct
fixes, are retained unchanged under `results/`.
