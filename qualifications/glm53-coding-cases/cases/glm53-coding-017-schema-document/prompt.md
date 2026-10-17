The repository contains `runbooks.py`, which builds the service runbook
document used by the on-call tooling, the document schema in `schema.json`,
and the test suite in `test_runbooks.py` (the tests carry a minimal
schema validator).

The suite currently fails: the generated runbook does not validate against
the schema. The validation test is already written and must not be
modified.

Fix `build_runbook` in `runbooks.py` so that the full test suite passes:
the generated document must satisfy every requirement in `schema.json`
(the failing requirement is the missing `owner` field). Do not modify
`test_runbooks.py`, `schema.json`, or any other file. Run
`python3 -m pytest -q` to verify.
