The repository contains `report.py`, a quarterly report renderer, and its
test suite in `test_report.py`.

The behavior tests pass, but the suite also contains a structural test that
currently fails: the currency formatting logic is duplicated in
`render_summary` and `render_ledger`.

Refactor `report.py` so the currency formatting exists exactly once — extract
a single helper and use it from both renderers. The rendered output must not
change: the two behavior tests pin the exact format, and the structural test
requires the duplicated expression to appear exactly once in the module
source. Do not modify `test_report.py` or any other file. Run
`python3 -m pytest -q` to verify.
