import pytest

import groups
from groups import flatten, unique


def test_flatten_still_works():
    assert flatten([[1, 2], [3]]) == [1, 2, 3]


def test_unique_still_works():
    assert unique(["a", "b", "a"]) == ["a", "b"]


def test_chunk_splits_evenly():
    assert groups.chunk([1, 2, 3, 4], 2) == [(1, 2), (3, 4)]


def test_chunk_last_group_may_be_short():
    assert groups.chunk([1, 2, 3, 4, 5], 2) == [(1, 2), (3, 4), (5,)]


def test_chunk_of_empty_input_is_empty():
    assert groups.chunk([], 3) == []


def test_chunk_rejects_non_positive_size():
    with pytest.raises(ValueError):
        groups.chunk([1, 2], 0)
