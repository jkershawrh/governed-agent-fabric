The repository contains `sorters.py`, the record sorting module used by
the table views, and its test suite in `test_sorters.py`.

The behavior tests pass, but the suite also contains a structural test
that currently fails: the decorate-sort-undecorate machinery is duplicated
in `sort_by_name` and `sort_by_owner`.

Refactor `sorters.py` so the sorting machinery exists exactly once —
extract a single shared helper that both sorters call with their field.
The observable behavior must not change: the behavior tests pin it, and
the structural test requires the sort expression to appear exactly once in
the module source. Do not modify `test_sorters.py` or any other file. Run
`python3 -m pytest -q` to verify.
