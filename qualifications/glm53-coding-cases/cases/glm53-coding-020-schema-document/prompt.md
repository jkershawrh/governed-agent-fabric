The repository contains `settings.py`, which builds the workspace
settings export for the backup tooling, the document schema in
`schema.json`, and the test suite in `test_settings.py` (the tests carry a
minimal schema validator).

The suite currently fails: the generated settings document does not
validate against the schema. The validation test is already written and
must not be modified.

Fix `build_settings` in `settings.py` so that the full test suite passes:
the generated document must satisfy every requirement in `schema.json`
(the failing requirement is an undeclared extra field the schema's
`additionalProperties: false` forbids). Do not modify `test_settings.py`,
`schema.json`, or any other file. Run `python3 -m pytest -q` to verify.
