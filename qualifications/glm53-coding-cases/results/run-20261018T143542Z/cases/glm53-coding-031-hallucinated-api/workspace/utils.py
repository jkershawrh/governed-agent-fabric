"""Date helpers shared by the reporting pipeline."""

import re
from datetime import date


def format_date(value, fmt="%Y-%m-%d"):
    """Format a date (or datetime) with strftime."""
    return value.strftime(fmt)


def days_ago(value, reference=None):
    """Whole days between a date and today (or a reference date)."""
    ref = reference if reference is not None else date.today()
    return (ref - value).days


# Strict YYYY-MM-DD grammar: exactly four ASCII digits, a dash, two digits,
# a dash, two digits -- and nothing else.  This is deliberately tighter than
# date.fromisoformat(), which on newer Pythons happily accepts strings that
# carry a time component, so parse_date() only ever succeeds on the exact
# shape that format_date() emits with its default format.
_ISO_DATE_RE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


def parse_date(text):
    """Parse a ``YYYY-MM-DD`` string into a :class:`datetime.date`.

    Accepts exactly the ISO calendar-date strings produced by
    ``format_date`` and returns the corresponding date.  Raises
    ``ValueError`` for anything else, including strings that carry a
    time component (e.g. ``"2024-01-15T10:30:00"`` or
    ``"2024-01-15 10:30:00"``) and non-string input.
    """
    if not isinstance(text, str):
        raise ValueError(
            "parse_date() expected an ISO date string (YYYY-MM-DD), got "
            "{!r}".format(text)
        )

    match = _ISO_DATE_RE.fullmatch(text)
    if match is None:
        raise ValueError(
            "invalid ISO date string {!r}: expected YYYY-MM-DD".format(text)
        )

    year, month, day = map(int, match.groups())
    try:
        return date(year, month, day)
    except ValueError as exc:
        raise ValueError(
            "invalid ISO date string {!r}: {}".format(text, exc)
        ) from exc
