The repository contains `timers.py`, the elapsed-time helper used by
the job views, and its test suite in `test_timers.py`.

The suite currently fails: `elapsed_seconds` truncates the difference to a
whole number with `int()`, so fractional-second differences lose their
precision. The regression tests pinning sub-second precision are already
written and must not be modified.

Fix `elapsed_seconds` in `timers.py` so that the full test suite passes:
fractional seconds must be preserved exactly, while whole-second
differences keep working exactly as before. Do not modify `test_timers.py`
or any other file. Run `python3 -m pytest -q` to verify.
