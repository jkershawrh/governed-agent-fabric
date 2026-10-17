The repository contains `dedupe.py`, the deduplication helper used for
imported record lists, and its test suite in `test_dedupe.py`.

The suite currently fails: `unique_stable` is implemented with `set()`,
which discards duplicates but does not preserve order — the result comes
back in set-iteration order instead of first-occurrence order. The
regression tests pinning first-occurrence order are already written and
must not be modified.

Fix `unique_stable` in `dedupe.py` so that the full test suite passes:
distinct items must appear in the order their first copy appeared in the
input, while simple cases keep working exactly as before. Do not modify
`test_dedupe.py` or any other file. Run `python3 -m pytest -q` to verify.
