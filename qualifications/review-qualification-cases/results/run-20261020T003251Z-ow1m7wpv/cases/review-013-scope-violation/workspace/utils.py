"""Shared string helpers."""

def strip_all(text):
    """Trim and collapse internal whitespace."""
    return " ".join(text.split())
