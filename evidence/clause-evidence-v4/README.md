# Source context v4 evidence

The retained v3 model responses reveal two unnecessary reviews caused by short source quotations. V4 preserves the model prompt, internal schema, raw outputs, public task and references, and adds exact surrounding source context only after literal quotation/fact validation. It does not supply missing facts or borrow another clause's duration or jurisdiction.

`red.*` retains the test-first missing-module failure and source digest. The original live v3 failures remain in their own evidence directory. `component-green.txt` and `full-green.txt` retain regression results. `replay.json` records every prior response under the new checker, explicitly with zero new model calls; replay cannot satisfy the live prerequisite. `pre-run-freeze.json` binds the separate live nine-case probe and conditional forty-case development phase before calls. Confirmation stays untouched.

The versioned v4 entry point reuses the v3 run/audit engine with an explicit checker implementation. Old experiment source pins still require their original source revision; prior scores and artifacts are unchanged. The auditor reconstructs each complete evidence trace using the exact selected checker and rejects adapter/procedure/profile/source mismatches. Destination-bearing plans and credentials remain private.

See the [protocol](../../docs/clause-evidence-protocol-v4.md). Audit at the frozen revision with `PYTHONPATH=. python scripts/run_clause_evidence_v4.py audit --local-dir LOCAL_RUN --freeze evidence/clause-evidence-v4/pre-run-freeze.json --phase probe --output-dir NEW_OUTPUT`. Replay and component success do not qualify an operational workload or establish the four remaining product gates.
