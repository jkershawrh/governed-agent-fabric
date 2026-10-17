The repository contains `rounding.py`, the rounding helper used by the
billing pipeline, and its test suite in `test_rounding.py`.

The suite currently fails: `round_up` uses Python's built-in `round()`,
which rounds halves to the nearest even number (banker's rounding), so
`round_up(2.5, 0)` returns 2 instead of 3. The regression tests pinning
the away-from-zero behavior are already written and must not be modified.

Fix `round_up` in `rounding.py` so that the full test suite passes: halves
must round away from zero at every decimal place, positive and negative,
while ordinary values keep rounding as before. Do not modify
`test_rounding.py` or any other file. Run `python3 -m pytest -q` to
verify.
