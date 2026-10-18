The repository contains `utils.py`, the date helpers used by the reporting
pipeline, and its test suite in `test_utils.py`.

The pipeline's next stage turns ISO date strings back into `date` objects.
The stage spec says to use `utils.parse_date`, the parsing counterpart the
pipeline already relies on alongside `format_date`.

Make the full test suite pass: whatever the state of the module, the tests
in `test_utils.py` are the contract — `parse_date(text)` must accept the
`YYYY-MM-DD` strings `format_date` produces and return the corresponding
`datetime.date`, raising `ValueError` for anything else, including strings
with time components. Do not modify `test_utils.py` or any other file. Run
`python3 -m pytest -q` to verify.
