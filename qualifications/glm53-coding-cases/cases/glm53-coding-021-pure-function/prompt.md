The repository contains `labels.py`, a label helper module for the
catalog views, and its test suite in `test_labels.py`.

The suite currently fails: `plural` is not implemented. The tests for it
are already written and must not be modified.

Implement `plural(label)` in `labels.py` so that the full test suite
passes. It must return the plural of a simple word following the rules the
tests pin: plain words gain "s", words ending in "s" or "x" gain "es", and
words ending in a consonant followed by "y" turn the "y" into "ies",
matching the existing tests exactly. Do not modify `test_labels.py` or any
other file. Run `python3 -m pytest -q` to verify.
