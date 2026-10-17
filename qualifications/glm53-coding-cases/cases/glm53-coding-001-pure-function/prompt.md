The repository contains `stats.py`, a small statistics module used by the
reporting pipeline, and its test suite in `test_stats.py`.

The suite currently fails: `median` is not implemented. The tests for it are
already written and must not be modified.

Implement `median(values)` in `stats.py` so that the full test suite passes.
It must return the middle value for odd-length input, the average of the two
middle values for even-length input, and raise `ValueError` for empty input,
matching the existing tests exactly. Do not modify `test_stats.py` or any
other file. Run `python3 -m pytest -q` to verify.
