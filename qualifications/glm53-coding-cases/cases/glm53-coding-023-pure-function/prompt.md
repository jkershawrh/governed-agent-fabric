The repository contains `intervals.py`, an interval helper module for
the scheduling views, and its test suite in `test_intervals.py`.

The suite currently fails: `intersection` is not implemented. The tests
for it are already written and must not be modified.

Implement `intersection(a_start, a_end, b_start, b_end)` in `intervals.py`
so that the full test suite passes. It must return the shared subinterval
as a `(start, end)` tuple when the two closed intervals overlap (including
single shared points) and `None` when they are disjoint, matching the
existing tests exactly. Do not modify `test_intervals.py` or any other
file. Run `python3 -m pytest -q` to verify.
