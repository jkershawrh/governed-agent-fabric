The repository contains `sequences.py`, a statistics module for the
monitoring pipeline, and its test suite in `test_sequences.py`.

The suite currently fails: `std_dev` is not implemented. The tests for it
are already written and must not be modified.

Implement `std_dev(values)` in `sequences.py` so that the full test suite
passes. It must return the population standard deviation (the square root
of the population variance) and raise `ValueError` for empty input,
matching the existing tests exactly. Do not modify `test_sequences.py` or
any other file. Run `python3 -m pytest -q` to verify.
