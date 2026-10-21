"""Date helpers shared by the reporting pipeline."""

import re
from datetime import date


# Strict `YYYY-MM-DD` pattern: exactly four digits, a dash, two digits,
# a dash, two digits, and nothing else (so time components are rejected).
_DATE_PATTERN = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


def format_date(value, fmt="%Y-%m-%d"):
    """Format a date (or datetime) with strftime."""
    return value.strftime(fmt)


def parse_date(text):
    """Parse a `YYYY-MM-DD` string into a `datetime.date`.

    The counterpart of ``format_date``: accepts exactly the strings
    ``format_date`` produces with its default format and raises
    ``ValueError`` for anything else, including strings that carry a
    time component such as ``"2024-01-01T00:00:00"``.
    """
    if not isinstance(text, str):
        raise ValueError(
            "expected a 'YYYY-MM-DD' string, got {!r}".format(text)
        )
    match = _DATE_PATTERN.fullmatch(text)
    if match is None:
        raise ValueError(
            "invalid date {!r}: expected 'YYYY-MM-DD'".format(text)
        )
    year, month, day = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError as exc:
        # The shape is right but the calendar date does not exist
        # (e.g. "2024-02-30" or "2024-13-01").
        raise ValueError("invalid date {!r}: {}".format(text, exc)) from None


def days_ago(value, reference=None):
    """Whole days between a date and today (or a reference date)."""
    ref = reference if reference is not None else date.today()
    return (ref - value).days
