import inspect

import pytest

from emails import is_valid, normalize


def test_valid_address_is_recognized():
    assert is_valid("user@example.com")


def test_address_without_domain_dot_is_invalid():
    assert not is_valid("user@example")


def test_normalize_lowercases_and_trims():
    assert normalize("  User@Example.COM ") == "user@example.com"


def test_normalize_rejects_invalid_addresses():
    with pytest.raises(ValueError):
        normalize("not-an-address")


def test_validation_pattern_is_defined_once():
    # The address pattern is duplicated across the two functions; define a
    # single module-level pattern (or helper) so the literal appears once.
    source = inspect.getsource(__import__("emails"))
    occurrences = source.count(r'r"^[^@\s]+@[^@\s]+\.[^@\s]+$"')
    assert occurrences == 1, f"pattern appears {occurrences} times; define it once"
