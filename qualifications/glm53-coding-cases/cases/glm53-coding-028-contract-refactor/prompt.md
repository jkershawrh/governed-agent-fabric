The repository contains `limits.py`, the result-limiting module used by
the list views, and its test suite in `test_limits.py`.

The behavior tests pass, but the suite also contains a structural test
that currently fails: the truncate-or-reject logic is duplicated in
`top_records` and `preview_lines`.

Refactor `limits.py` so the limiting logic exists exactly once — extract a
single shared limiter that both helpers call. The observable behavior must
not change: the behavior tests pin it, and the structural test requires
the truncating slice to appear exactly once in the module source. Do not
modify `test_limits.py` or any other file. Run `python3 -m pytest -q` to
verify.
