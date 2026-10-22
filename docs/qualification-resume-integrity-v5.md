# Qualification measurement integrity, revision v5

`coding-judge/v5-isolated-completion` is a new measurement revision. Existing
protocols v1–v4, frozen corpora and historical results remain unchanged. Their
results cannot be resumed, relabelled as hidden-test evidence, or promoted into
v5 evidence. These repairs do not qualify a model or establish that an earlier
model response exploited the old judge.

Before the first case attempt the parent seals `run-checkpoint.json`. The
immutable contract binds the exact model, endpoint, credential-source label
(never a credential value), visibility, verifier mode, source revision, runner,
sandbox and completion-observer bytes, Python/pytest runtime, system messages,
token and time budgets, ordered corpus manifest, prompts, workspace/test files
and verifiers. Resume rejects changed, missing, corrupt or expired scope.
Checksums detect edits and bind supplied bytes; they do not authenticate an
independent producer or protect against an owner rewriting all history.

Each case moves from `not_started` to `running` before transport is invoked.
Its full parent-returned outcome, original start/end times and evidence-file
digests are sealed at completion. A process-shared nonblocking run lock stops
two resume processes from claiming the same case. A lost in-flight attempt is
uncertain and cannot be retried automatically. Completed failures, including
transport failures that produced no response file, remain in the denominator
and are not called again. Only never-attempted cases can continue. Completed
run replay validates the original summary and returns its original exit code
without calls, writes, imports or renewed observation/expiry timestamps.

The policy is at least 90% of the full frozen corpus, rounded up: 54/60 and
27/30. An explicit threshold may be stricter, never weaker or greater than the
denominator. Duplicate case IDs, omitted case directories, incomplete target
counts, wrong/duplicate case outcomes and mixed reported model identities
cannot produce a passing aggregate. Any integrity failure vetoes the aggregate;
it cannot be absorbed into the 10% ordinary-failure allowance. The v5 coding declaration pins the current
60-case manifest without editing its frozen contents.

Coding completion remains **provisional and not qualified**, even if all
thresholds are met. This applies to every effective code-mode run, including
custom or copied corpora, mixed code/response corpora and `--verifier-mode code`.
The exact per-case modes are resolved from the frozen declarations and CLI
override before measurement and bound into the checkpoint; a reported response
mode cannot weaken that boundary. Summary counts and the interface description
use those frozen effective modes; returned mode labels remain separate diagnostic
counts. The canonical coding corpus also retains
its conservative blocked boundary. The parent records exit code **3** and creates no capability
record, receipt or arf! import. Candidate code shares an interpreter with the
pytest observer; completion consistency is not independent adversarial
attestation. Qualification requires a future protected supervisor outside that
interpreter, plus a separately declared trust and evaluation protocol.
Response corpora retain their existing limited frozen-verifier semantics and
end at a summary; they also create no qualification export.

The offline regression suite uses synthetic corpora and model/containment
stubs. It covers immutable resume scope, preserved failures and timestamps,
interrupted attempts, concurrent ownership, complete denominators and blocked
coding exports. It makes no provider or infrastructure calls and reads no
credentials. The initial 13-test RED run retained 21 assertion failures in the
current task's `outputs/fabric-resume-integrity-red.txt`; later tests broaden
coverage and are not claimed as historical preimplementation RED evidence.
