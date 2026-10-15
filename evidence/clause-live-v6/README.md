# Optional live adapter v6: engineering evidence

Six adapter checks and the then-current full 366-test suite pass. The checker itself is unchanged from the 89-response replay. The optional wrapper, pipeline registration and proxy dispatch now bind its separate procedure, source files, internal response schema and original prompt. References remain outside the actor payload. Source recovery retains both the raw model quotation and the independently recovered source support.

Five tests and the protocol preceded implementation; `initial-red.*` and `initial-tests.py.txt` retain the missing-module error. `implementation-check-1.txt` records four passes and one wrong test expectation: the established timeout outcome is `deadline_exceeded`, not `timeout`. Correcting that assertion did not change product behavior.

A sixth test then exposed a real gap: directly editing a prepared plan could bypass the wrapper's 128-token limit at freeze. `budget-behavior-red.*`, `budget-pre-repair.py.txt` and `budget-tests.py.txt` preserve the failure before repair. Plan validation now binds 128 output tokens, 30-second HTTP timeout, 40-second worker deadline and one trial for this adapter. The generic transport also rejects altered v6 limits before a request. `component-green.txt` and `full-green.txt` retain passing results.

The tests cover changed identity, absent catalog entry, truncation, missing/inconsistent/noninteger usage, context/output limits, unsupported evidence, source recovery and a worker deadline with one attempted request and no retry. These are mocked transport checks, not live or fresh quality evidence. A separate [nine-case live probe](../../docs/clause-live-probe-v6.md) is required; new references and fresh evaluation remain separate.
