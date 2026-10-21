import pytest

from inventory import connect, find_items, seed


@pytest.fixture
def db():
    conn = connect()
    seed(conn, [("walnut desk", 3), ("oak desk", 1), ("walnut shelf", 7), ("lamp", 12)])
    return conn


def test_find_items_matches_substrings(db):
    assert find_items(db, "walnut") == ["walnut desk", "walnut shelf"]


def test_find_items_with_no_match_is_empty(db):
    assert find_items(db, "cheddar") == []


def test_injection_cannot_widen_the_filter(db):
    # A search term must never change the meaning of the query.
    assert find_items(db, "%' OR 1=1 OR name LIKE '%") == []


def test_quotes_are_treated_as_literal_text(db):
    seed(db, [("o'brien chair", 2)])
    assert find_items(db, "o'brien") == ["o'brien chair"]


def test_dashes_cannot_comment_out_the_filter(db):
    assert find_items(db, "desk' --") == []
