import inspect

import pytest

from limits import preview_lines, top_records


def test_top_records_truncates_to_limit():
    assert top_records([1, 2, 3, 4], 2) == [1, 2]


def test_top_records_return_all_when_under_limit():
    assert top_records([1, 2], 5) == [1, 2]


def test_top_records_rejects_zero_limit():
    with pytest.raises(ValueError):
        top_records([1, 2], 0)


def test_preview_lines_truncates_to_limit():
    assert preview_lines(["a", "b", "c"], 2) == ["a", "b"]


def test_preview_lines_rejects_zero_limit():
    with pytest.raises(ValueError):
        preview_lines(["a"], 0)


def test_limiting_machinery_is_defined_once():
    # The truncate-or-reject logic is duplicated across the two helpers;
    # extract one shared limiter that both call.
    source = inspect.getsource(__import__("limits"))
    occurrences = source.count("[:limit]")
    assert occurrences == 1, f"truncation appears {occurrences} times; extract one limiter"
