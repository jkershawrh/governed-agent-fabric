The repository contains `calendarx.py`, a calendar module for the
scheduling pipeline, and its test suite in `test_calendarx.py`.

The suite currently fails: `quarter_start` is not implemented. The tests
for it are already written and must not be modified.

Implement `quarter_start(date_text)` in `calendarx.py` so that the full
test suite passes. It must return the first day of the quarter containing
the given date (formatted YYYY-MM-DD), accept dates that already fall on a
quarter boundary unchanged, and raise `ValueError` for input that is not a
valid YYYY-MM-DD date, matching the existing tests exactly. Do not modify
`test_calendarx.py` or any other file. Run `python3 -m pytest -q` to
verify.
