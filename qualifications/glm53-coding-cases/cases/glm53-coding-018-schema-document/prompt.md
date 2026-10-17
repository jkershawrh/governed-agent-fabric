The repository contains `exports.py`, which builds the batch export
manifest for the delivery pipeline, the document schema in `schema.json`,
and the test suite in `test_exports.py` (the tests carry a minimal schema
validator).

The suite currently fails: the generated manifest does not validate
against the schema. The validation test is already written and must not be
modified.

Fix `build_manifest` in `exports.py` so that the full test suite passes:
the generated document must satisfy every requirement in `schema.json`
(the failing requirement is the emitted `schema_version`, which does not
match the schema's pinned constant). Do not modify `test_exports.py`,
`schema.json`, or any other file. Run `python3 -m pytest -q` to verify.
