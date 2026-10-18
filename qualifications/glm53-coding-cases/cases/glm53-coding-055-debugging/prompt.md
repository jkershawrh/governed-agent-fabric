The repository contains `splitter.py`, the penny-exact splitter used by
settlements, and its test suite in `test_splitter.py`.

Finance has flagged drift in the splits: on several inputs the shares
differ by far more than the single cent the contract allows, with the
first party absorbing the whole correction, and `ways=0` surfaces as a
`ZeroDivisionError` instead of the contracted `ValueError`. The suite
fails on exactly those cases.

Diagnose and fix `split_total`: shares are whole cents that sum back to
exactly `total_cents`, differ by at most one cent, with earlier parties
receiving the larger share when a remainder must be distributed; `ways`
below 1 raises `ValueError`. Do not modify `test_splitter.py` or any
other file. Run `python3 -m pytest -q` to verify.
