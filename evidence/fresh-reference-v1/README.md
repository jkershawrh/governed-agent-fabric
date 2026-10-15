# Fresh public reference preparation evidence

Read the [protocol](../../docs/fresh-reference-protocol-v1.md) and [results/limits](../../docs/fresh-reference-results-v1.md). This is an 80-case preparation record with zero inference calls; all semantic reference states remain AMBER.

- `feasibility-inventory.json`: counts inspected before choosing the new source pool; no candidate text or predictions were inspected to choose the protocol.
- `tdd-red.json`, `tdd-red.txt`: baseline revision, test/protocol digests and missing-module failure before implementation.
- `component-tests.txt`: the first implementation's retained excluded-document validation failure. No separate intermediate source snapshot was captured.
- `component-green.json`, `component-green.txt`: eight passing checks with unchanged initial test/protocol bindings and final implementation hashes.
- `preparation-freeze.json`: exact source/protocol/history hashes and command before selecting the public cases.
- `preparation-output.txt`, `prepared/preparation-report.json`: complete selection accounting and cohort bindings.
- `prepared/qualification-candidates.json`, `prepared/confirmation-candidates.json`: all 80 provisional cases and source-audit rows. These contain annotations and must not be supplied to a blinded reviewer or candidate model.
- `prepared/review-packet.json`: combined field-blinded packet for independent review; no completed review.
- `integrity-check.json`: complete packet binding, source isolation and exact input/text overlap checks. No near-duplicate or training-contamination guarantee.
- `full-tests.json`, `full-tests.txt`: 268-test regression result, exact command, source hashes and preserved test output.
- `manifest.json`: hashes of this retained evidence and the verification summary.

The freeze records the pre-commit HEAD; its file hashes identify the tested working sources. Hashes are content bindings, not independent attestation. Earlier model outcomes and labels are unchanged. Never turn AMBER references into a passing capability record through a boolean override.

Dataset attribution and CC BY 4.0 provenance are included in the linked results and original protocol. No credentials or private workload captures are included.
