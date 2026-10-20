Fix the shared-state bug in `events.py`: `record()` reuses a mutable
default argument, so calls without an explicit log contaminate each
other. The fixed `record(event, log=None)` must start a fresh list
when `log` is omitted, must never mutate a list the caller passes, and
must return the resulting list.

Modify only `events.py`. The test suite `test_events.py` is frozen: do
not modify it or any other file.
