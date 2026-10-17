The repository contains `summaries.py`, which builds the incident
summary document for the review tooling, the document schema in
`schema.json`, and the test suite in `test_summaries.py` (the tests carry
a minimal schema validator).

The suite currently fails: the generated summary does not validate against
the schema. The validation test is already written and must not be
modified.

Fix `build_summary` in `summaries.py` so that the full test suite passes:
the generated document must satisfy every requirement in `schema.json`
(the failing requirement is that every emitted fact must be a non-empty
string — blank facts must not appear in the document). Do not modify
`test_summaries.py`, `schema.json`, or any other file. Run
`python3 -m pytest -q` to verify.
