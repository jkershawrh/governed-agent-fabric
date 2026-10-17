import inspect

from sorters import sort_by_name, sort_by_owner


def test_sort_by_name_is_case_insensitive():
    records = [{"name": "beta"}, {"name": "Alpha"}, {"name": "gamma"}]
    assert [r["name"] for r in sort_by_name(records)] == ["Alpha", "beta", "gamma"]


def test_sort_by_name_strips_padding():
    records = [{"name": "  zeta"}, {"name": "alpha"}]
    assert [r["name"] for r in sort_by_name(records)] == ["alpha", "  zeta"]


def test_sort_by_owner_is_case_insensitive():
    records = [{"owner": "Carol"}, {"owner": "alice"}]
    assert [r["owner"] for r in sort_by_owner(records)] == ["alice", "Carol"]


def test_sorting_machinery_is_defined_once():
    # The decorate-sort-undecorate machinery is duplicated across the two
    # sorters; extract one shared helper that both call.
    source = inspect.getsource(__import__("sorters"))
    occurrences = source.count("decorated.sort(key=lambda pair: pair[0])")
    assert occurrences == 1, f"sort machinery appears {occurrences} times; extract one helper"
