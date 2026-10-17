The repository contains `receipts.py`, which builds the payment receipt
document for the ledger tooling, the document schema in `schema.json`, and
the test suite in `test_receipts.py` (the tests carry a minimal schema
validator).

The suite currently fails: the generated receipt does not validate against
the schema. The validation test is already written and must not be
modified.

Fix `build_receipt` in `receipts.py` so that the full test suite passes:
the generated document must satisfy every requirement in `schema.json`
(the failing requirement is the emitted `currency` value, which does not
match the schema's enumerated allowed values). Do not modify
`test_receipts.py`, `schema.json`, or any other file. Run
`python3 -m pytest -q` to verify.
