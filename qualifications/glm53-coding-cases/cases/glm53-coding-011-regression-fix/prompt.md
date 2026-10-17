The repository contains `durations.py`, the duration formatter used by
the activity feed, and its test suite in `test_durations.py`.

The suite currently fails: `humanize` accepts zero and negative durations.
Zero renders as "0h 0m" and negatives render with a negative hour count
instead of raising. The regression tests requiring `ValueError` for zero
and negative input are already written and must not be modified.

Fix `humanize` in `durations.py` so that the full test suite passes:
durations of zero or fewer minutes must raise `ValueError`, while positive
durations keep formatting exactly as before. Do not modify
`test_durations.py` or any other file. Run `python3 -m pytest -q` to
verify.
