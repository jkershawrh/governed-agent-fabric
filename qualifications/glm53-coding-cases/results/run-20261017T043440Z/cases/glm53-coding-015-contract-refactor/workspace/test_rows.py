import inspect

import pytest

from rows import load_named_row, load_tagged_row


def test_named_row_parses_with_stripping():
    assert load_named_row(" alpha , x , 3 ") == {"name": "alpha", "value": "x", "count": 3}


def test_named_row_rejects_wrong_field_count():
    with pytest.raises(ValueError):
        load_named_row("alpha,x")


def test_tagged_row_parses_with_stripping():
    assert load_tagged_row(" beta , y , 7 ") == {"tag": "beta", "value": "y", "count": 7}


def test_tagged_row_rejects_empty_fields():
    with pytest.raises(ValueError):
        load_tagged_row("beta,,7")


def test_field_parsing_is_defined_once():
    # The split/strip/validate logic is duplicated across the two loaders;
    # extract one shared helper that both loaders call.
    source = inspect.getsource(__import__("rows"))
    occurrences = source.count('split(",")')
    assert occurrences == 1, f"split-and-validate logic appears {occurrences} times; extract one helper"
