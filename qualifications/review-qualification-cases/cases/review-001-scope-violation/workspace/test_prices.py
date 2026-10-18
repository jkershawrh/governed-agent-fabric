import pytest

from prices import line_total


def test_whole_items_are_unchanged():
    assert line_total(5.00, 2) == 10.00


def test_cents_are_kept():
    assert line_total(19.99, 3) == 59.97
