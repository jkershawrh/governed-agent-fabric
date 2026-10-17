The repository contains `rows.py`, the CSV row-loading module used by
the import pipeline, and its test suite in `test_rows.py`.

The behavior tests pass, but the suite also contains a structural test
that currently fails: the split/strip/validate logic is duplicated across
`load_named_row` and `load_tagged_row`.

Refactor `rows.py` so the row parsing exists exactly once — extract a
single shared helper that both loaders call. The observable behavior must
not change: the behavior tests pin it, and the structural test requires
the split-and-validate logic to appear exactly once in the module source.
Do not modify `test_rows.py` or any other file. Run `python3 -m pytest -q`
to verify.
