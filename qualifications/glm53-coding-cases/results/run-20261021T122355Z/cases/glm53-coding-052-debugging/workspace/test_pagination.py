import pytest

from pagination import page_count, page_items, page_slice

ALPHA = [f"item-{i}" for i in range(45)]


def test_page_slice_is_one_based():
    assert page_slice(1, 20) == (0, 20)
    assert page_slice(2, 20) == (20, 40)
    assert page_slice(3, 20) == (40, 60)


def test_first_page_starts_at_the_beginning():
    assert page_items(ALPHA, 1, 20) == ALPHA[:20]


def test_middle_pages():
    assert page_items(ALPHA, 2, 20) == ALPHA[20:40]


def test_last_partial_page():
    assert page_items(ALPHA, 3, 20) == ALPHA[40:]


def test_page_past_the_end_is_empty():
    assert page_items(ALPHA, 4, 20) == []


def test_page_zero_is_rejected():
    with pytest.raises(ValueError):
        page_items(ALPHA, 0, 20)


def test_negative_page_is_rejected():
    with pytest.raises(ValueError):
        page_items(ALPHA, -1, 20)


def test_page_count_covers_partial_pages():
    assert page_count(45, 20) == 3
    assert page_count(40, 20) == 2
    assert page_count(0, 20) == 0
    assert page_count(1, 20) == 1
