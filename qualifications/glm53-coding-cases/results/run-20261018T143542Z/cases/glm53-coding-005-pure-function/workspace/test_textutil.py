import pytest

from textutil import truncate, wrap


def test_short_text_is_returned_unchanged():
    assert truncate("hello", 10) == "hello"


def test_long_text_is_cut_with_ellipsis():
    assert truncate("hello world", 8) == "hello w…"


def test_wrap_breaks_long_text_into_lines():
    lines = wrap("the quick brown fox jumps", 10)
    assert all(len(line) <= 10 for line in lines)
    assert " ".join(lines) == "the quick brown fox jumps"


def test_wrap_keeps_a_line_that_already_fits():
    lines = wrap("alpha beta", 10)
    assert lines == ["alpha beta"]


def test_wrap_requires_positive_width():
    with pytest.raises(ValueError):
        wrap("anything", 0)
