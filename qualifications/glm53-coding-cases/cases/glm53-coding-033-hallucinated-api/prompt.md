The repository contains `ledger.py`, the double-entry ledger behind the
finance exports, and its test suite in `test_ledger.py`.

Month-end reporting needs the ledger as CSV. The reporting spec says to
use `Ledger.export_csv()` — the export method the finance tooling lost in
the last migration.

Make the full test suite pass: whatever the state of the module, the tests
in `test_ledger.py` are the contract — `export_csv()` must return CSV text
with the pinned header `date,account,amount_cents,memo` and one row per
entry in insertion order, quoting only where CSV requires it. Do not
modify `test_ledger.py` or any other file. Run `python3 -m pytest -q` to
verify.
