The repository contains `shifts.py`, a shift-scheduling helper, and its test
suite in `test_shifts.py`.

The suite currently fails: `next_day` performs day arithmetic manually with a
fixed 30-day month, so it is wrong at real month boundaries. The regression
tests are already written and must not be modified.

Fix `next_day` in `shifts.py` so it returns the correct calendar day after the
given date for every case in the suite, including month ends, year ends and
non-leap February. You may use the Python standard library (`datetime` is
available). Do not modify `test_shifts.py` or any other file. Run
`python3 -m pytest -q` to verify.
