The repository contains `grouping.py`, a grouping helpers module for
record pipelines, and its test suite in `test_grouping.py`.

The suite currently fails: `index_by` is not implemented. The tests for it
are already written and must not be modified.

Implement `index_by(items, key)` in `grouping.py` so that the full test
suite passes. It must return a dict mapping the result of calling `key` on
each item to that item, with later items overwriting earlier ones when
they share a key, and return an empty dict for empty input, matching the
existing tests exactly. Do not modify `test_grouping.py` or any other
file. Run `python3 -m pytest -q` to verify.
