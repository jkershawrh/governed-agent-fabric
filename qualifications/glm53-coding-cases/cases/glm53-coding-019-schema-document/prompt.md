The repository contains `policies.py`, which builds the access policy
statement for the guardrail tooling, the document schema in `schema.json`,
and the test suite in `test_policies.py` (the tests carry a minimal schema
validator).

The suite currently fails: the generated policy does not validate against
the schema. The validation test is already written and must not be
modified.

Fix `build_policy` in `policies.py` so that the full test suite passes:
the generated document must satisfy every requirement in `schema.json`
(the failing requirement is the missing `enforcement` field, whose allowed
values the schema enumerates). Do not modify `test_policies.py`,
`schema.json`, or any other file. Run `python3 -m pytest -q` to verify.
