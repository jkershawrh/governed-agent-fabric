The repository contains `emails.py`, the address validation module used
by the communication tools, and its test suite in `test_emails.py`.

The behavior tests pass, but the suite also contains a structural test
that currently fails: the address validation pattern is duplicated in
`is_valid` and `normalize`.

Refactor `emails.py` so the validation pattern is defined exactly once —
for example as a single module-level compiled pattern or helper used by
both functions. The observable behavior must not change: the behavior
tests pin it, and the structural test requires the pattern literal to
appear exactly once in the module source. Do not modify `test_emails.py`
or any other file. Run `python3 -m pytest -q` to verify.
