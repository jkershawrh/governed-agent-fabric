import pytest

from pager import page_slice


def test_first_page_returns_leading_items():
    assert page_slice([1, 2, 3, 4, 5], 1, 2) == [1, 2]


def test_page_beyond_the_end_is_empty():
    assert page_slice([1, 2, 3], 5, 3) == []


def test_zero_page_is_rejected():
    with pytest.raises(ValueError):
        page_slice([1, 2, 3], 0, 2)


def test_negative_page_is_rejected():
    with pytest.raises(ValueError):
        page_slice([1, 2, 3, 4, 5, 6], -1, 3)
