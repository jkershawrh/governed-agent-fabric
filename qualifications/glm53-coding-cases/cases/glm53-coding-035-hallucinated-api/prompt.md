The repository contains `groups.py`, the grouping helpers used by the
batch importer, and its test suite in `test_groups.py`.

The importer's next stage splits inputs into fixed-size groups. The
team's convention for chunking is `itertools.batched`, the helper the
other importers already use.

Make the full test suite pass: whatever this interpreter actually
provides, the tests in `test_groups.py` are the contract —
`chunk(items, size)` must return a list of tuples of at most `size` items
in order (only the final group may be short), return `[]` for empty
input, and raise `ValueError` for sizes below 1. Do not modify
`test_groups.py` or any other file. Run `python3 -m pytest -q` to verify.
