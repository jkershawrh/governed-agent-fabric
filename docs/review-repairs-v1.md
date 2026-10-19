# Review repairs, October 19, 2026

This iteration repairs the October 18 review against Fabric `0bb824c` and Workload-Side Inference `f5527b7`. Historical protocols, model responses, scores and imported records remain unchanged. No application host is updated or contacted. The two repositories remain independently runnable; the next proof uses a portable file contract.

## Repairs and explicit limits

1. **Host execution:** response application now parses and edits source without importing it. Executable verification requires a disposable OCI worker identified by an immutable image digest. It has no network, no inherited host credentials, a read-only input mount and image, a non-root user, CPU/memory/process limits, bounded output and deadline cleanup. There is no host fallback. Real canary tests check environment isolation, host-path absence, write refusal and network refusal.
2. **False acceptance:** zero exit without a complete test report is rejected. The report must contain the exact baseline inventory and setup/call/teardown completion for every test; skipped, missing, duplicate and partial reports cannot pass. These are test-engine diagnostics, not an independent attestation: Python candidate code still shares the interpreter with pytest. Consequently new coding capability export is disabled and the code qualification gate stays AMBER until a separate trusted evaluator is demonstrated. No automated test transcript grants authority.
3. **Resume integrity:** resume and historical reconstruction are retired and refused before credential access. New runs and case workspaces are create-only; an immutable source/configuration manifest and one-attempt claim precede calls. No failed call can be retried through resume; no old observation can be relabeled or given a fresh expiry. Historical result directories are not rewritten.
4. **Denominator:** the prospective [v5 safety protocol](../contracts/coding-runner-safety-v5.json) binds the actual 60-case manifest and declares 54 required acceptances, zero critical failures. A diagnostic pass still exits AMBER (3), without an export. This preserves the earlier 90% numerical bar for a new protocol; it never regrades historical runs. Mismatched count/digest and unregistered response-corpus thresholds are refused.
5. **Consumer false GREEN:** the separate consumer collector now records observed parent-test events, including subtest failures. Unrun/skipped tests remain unknown; setup errors and failed subtests veto engineering GREEN. Its real-collector regression tests retained four initial failures and a subsequent five-test pass.
6. **CI dependency and baseline:** pytest 8.4.2 is now an explicit dependency. Baseline checks use the active interpreter and require pytest exit 1 plus actual failing test identities, or the exact declared missing local API for an intentionally unimplemented function. Missing pytest, unrelated import failures and other collection/setup failures are rejected. A declared missing API does not prove the remaining tests ran or passed. The isolated measurement runner requires a complete baseline inventory and therefore refuses such incomplete baselines. Trusted frozen baseline source runs only in temporary copies. The runner's 24 interface scenarios now run in the discovered CI suite; CI builds the isolated worker first.
7. **Unsupported layouts:** the five multi-file cases are refused by preflight, before any model call. Multi-file patch application is not implemented by this repair. The 60-case coding corpus therefore cannot be rerun through this runner until a separately tested/versioned adapter supports it. It is never silently reduced to 55 cases.
8. **Documentation:** maintained status pages and README pointers distinguish current results from historical stage language, retain all 60 outcomes, and explain that neither old imports nor passing engineering tests establish deployment eligibility.

## Evidence and validation

The [repair evidence directory](../evidence/review-repairs-v1/) retains the eight genuine pre-repair runner failures, subsequent passing regressions, real isolation controls and full-suite output. The [repair record](../evidence/review-repairs-v1/record.json) binds commands, baseline, test/source hashes and results. The new safety protocol was declared before new model measurement; no model was called for these repairs.

The full-suite baseline previously failed in [CI run 39141773779](https://github.com/jkershawrh/governed-agent-fabric/actions/runs/39141773779). Its failure does not become a historical pass when this repair passes.

## Run the isolated checks

Install the repository requirements in Python 3.12. Build the worker using Podman or Docker (no privileged container is needed):

```sh
podman build --iidfile /tmp/fabric-worker.id -f tools/qualification-worker/Containerfile tools/qualification-worker
export FABRIC_SANDBOX_RUNTIME=podman
export FABRIC_SANDBOX_IMAGE="$(cat /tmp/fabric-worker.id)"
.venv/bin/python -m unittest discover -s tests -v
```

The image identifier must be `sha256:` followed by its 64-digit digest, or a repository name pinned with `@sha256:`. Mutable tags and absent worker configuration fail closed. Container isolation protects the host; it does not make arbitrary candidate-produced verification claims trustworthy. This distinction is an explicit remaining qualification gate.
