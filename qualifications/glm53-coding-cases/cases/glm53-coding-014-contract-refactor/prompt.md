The repository contains `clamps.py`, the range helper module used by
the scaling pipeline, and its test suite in `test_clamps.py`.

The behavior tests pass, but the suite also contains a structural test
that currently fails: the bound-constraint branches are duplicated —
`rescale` repeats the clamping logic that `clamp` already implements.

Refactor `clamps.py` so the clamping logic exists exactly once: `rescale`
must call `clamp` (or a shared helper) instead of repeating the bound
branches. The observable behavior must not change: the behavior tests pin
it, and the structural test requires `rescale` to call `clamp` with the
duplicated branches removed. Do not modify `test_clamps.py` or any other
file. Run `python3 -m pytest -q` to verify.
