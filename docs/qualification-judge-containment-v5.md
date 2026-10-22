# Coding judge containment and completion, v5

The October 18 fault review reproduced host access in generated code and false
acceptance of an immediate successful process exit. The repaired runner applies
OS containment to candidate imports, baseline tests, acceptance tests and response
verifiers. Compilation uses Python's static compiler without executing candidate
code in the controller.

Every execution uses a fresh temporary workspace. The current adapter supports
non-root macOS with an enforced Seatbelt profile. It clears host credentials and
Python/pytest environment settings, permits only declared runtime/tool reads,
denies external filesystem and network access, and makes the supervisor and
code-mode Python source/tests read-only. Fork and spawn are denied, process/output/file
limits are enforced, and timeout cleanup reaps the process. Unsupported hosts,
including Linux until a separate enforced adapter exists, refuse execution with
no unrestricted fallback. Per-file/process limits are not aggregate disk or
memory quotas; those remain a limit for hostile workload isolation.
Runtime/pytest availability is checked before the
first model call. The repository's previous missing pytest dependency is now
declared in `requirements.txt`.

The parent checks workspace permissions, regular-file identity and bounded
inventory after execution and before reading, restoring or copying child files.
Symlinks, hardlinks, special files and unreadable directories cannot turn the
controller into a deputy for an outside read/write. Unsafe trees are not copied
into retained evidence; the response and controller logs remain. Candidate
deletion or permission changes produce a failed case rather than aborting the
whole run.

Before candidate execution, the controller derives a test-definition inventory
and literal parameter cardinalities from the frozen tests without importing the
candidate. Dynamic cardinalities without a manifest are refused. Tests run
without inherited filters, plugin autoload or conftest files. A normal-return
observer reports every selected case's setup/call/teardown and any subtest or
collection failure. An empty, incomplete, substituted or contradictory inventory
cannot pass. An immediate `os._exit(0)` leaves no completion and is rejected;
exit zero alone is never acceptance. The parent persists the observation outside
the sandbox and verifies frozen test bytes again.

This establishes **completion consistency, not independent adversarial
attestation**. Candidate code and pytest still share Python memory, so a hostile
candidate could forge in-memory framework state. Therefore even successful case
observations cannot produce a qualified coding record: the aggregate is
provisional, exits **3**, and creates no record, receipt or arf! import. A future
independent judge must run protected assertions outside the candidate interpreter
and communicate over a separately declared, narrow data interface.

There are supported-workload limits too: the response applicator handles one
module; existing multi-module cases are refused before a model call and veto
aggregate integrity rather than becoming model-quality failures. The current
single-process profile cannot qualify cases requiring a subprocess. No corpus
case is silently dropped and the denominator stays 60.

The [v5 protocol](../contracts/glm53-coding-qualification-protocol-v5.json) freezes
the 90% threshold (**54/60**, retaining **27/30**), zero critical/integrity failures,
and blocked export. [Resume integrity](qualification-resume-integrity-v5.md)
describes immutable scope, original timestamps, retained failures, no retry of
uncertain attempts, and concurrent-run exclusion. Historical protocols, frozen
cases, results and imported records are preserved; these code changes do not
certify or revoke historical measurements.

Regression tests use synthetic canaries and stub responses. They cover host
environment exclusion, outside-file and network denial, protected verifier files,
actual early exit, a correct frozen-case fix, missing case completion, hidden
filters, alias/deletion/permission side effects and unsupported-case refusal.
They establish no model-quality, infrastructure, deployment or owner-value result.
