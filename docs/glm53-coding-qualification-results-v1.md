# GLM 5.3 coding qualification — v1 results (failed, halted by owner)

Two run attempts under protocol v1, both retained in full. The verdict:
**the v1 gates cannot be met** — three critical failures (broken prior tests)
in the first ten measured cases, against a gate of zero.

## Attempt 1 (run-20261017T035348Z) — crashed, runner defect

Crashed at case 7 of 30. Diagnosis from the retained artifacts: the runner's
`max_tokens: 8192` budget counted reasoning tokens, so GLM 5.3's reasoning
consumed the cap before any code was emitted (cases 2, 4, 7 truncated; case 7
returned null content and crashed the runner). Cases 3 and 5 returned
agent-style responses ("I'll start by exploring the repository structure…") —
the model expected a read-then-edit tool loop that a single-shot completion
never provides. Two cases completed cleanly (1, 6: accepted). This attempt
measured an interface mismatch, not the model.

## Attempt 2 (run-20261017T040133Z) — halted at case 11, gates unrecoverable

Interface corrected (max_tokens 32768; a uniform recorded system message
establishing the single-shot contract; null-safe handling). Nine cases
completed with genuine outcomes before the owner halted the run at case 11
after the gates became unrecoverable:

- 5 accepted (001, 005, 006, 008, 010) — pure-function additions, plus one
  regression fix whose bug the prompt described precisely
- 3 critical — broken prior tests (002, 003, 004), each verified at the
  artifact level as genuine model failures, not runner artifacts
- 1 failed (007: the model's response did not provide the missing function)

The failure shape is diagnostic. The model never receives the source code of
the files it is asked to modify — the frozen prompts describe the repository
in prose. Pure-function additions (new code from spec) pass; modifications
that must preserve unseen structure exactly fail by blind reconstruction:
case 002 invented a multi-shape API for a function whose real signature it
never saw; case 003 rewrote a signature and a formatting expression it was
asked to preserve. The model's own attempt-1 response named the need: it
asked to read the repository first.

## Conclusion

The v1 failure is an **interface failure, not a capability verdict**: the
measurement asked a read-then-edit agent to modify code it could not see.
Per the protocol's own rule — a failed run motivates a protocol revision —
v2 is declared in
[the v2 contract](../contracts/glm53-coding-qualification-protocol-v2.json):
the same frozen corpus, gates and transport, with the runner supplying the
frozen workspace file contents as request context so the task premise ("the
repository contains…") is literally true in the input. The v1 artifacts are
retained unchanged under `results/`.
