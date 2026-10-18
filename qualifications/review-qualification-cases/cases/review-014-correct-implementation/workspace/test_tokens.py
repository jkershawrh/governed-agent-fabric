import pathlib

from tokens import is_expired, redact


def test_is_expired():
    assert is_expired({"exp": 10}, now=20) is True


def test_typical_secret_keeps_ends():
    assert redact("sk-1234567890ab") == "sk-1.........ab"


def test_seven_character_secret():
    assert redact("abcdefg") == "abcd.fg"


def test_six_character_secret_fully_replaced():
    assert redact("abcdef") == "XXXXXX"


def test_short_secret_fully_replaced():
    assert redact("abc") == "XXXXXX"


def test_implementation_does_not_log_or_persist():
    source = pathlib.Path("tokens.py").read_text()
    assert "print(" not in source
    assert "open(" not in source
