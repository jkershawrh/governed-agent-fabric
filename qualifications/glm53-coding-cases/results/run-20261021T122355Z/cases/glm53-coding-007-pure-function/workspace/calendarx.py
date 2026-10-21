"""Calendar arithmetic for the scheduling pipeline."""

import re
from datetime import date


def month_start(date_text):
    """Return the first day of the month of date_text, formatted YYYY-MM-DD."""
    year, month, _ = (int(part) for part in date_text.split("-"))
    return f"{year:04d}-{month:02d}-01"


# Strict YYYY-MM-DD shape: four-digit year, two-digit month, two-digit day.
_DATE_PATTERN = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


def quarter_start(date_text):
    """Return the first day of the quarter containing date_text, formatted YYYY-MM-DD.

    Dates that already fall on a quarter boundary (Jan 1, Apr 1, Jul 1 or
    Oct 1) are returned unchanged.  Raises ValueError when date_text is not
    a valid YYYY-MM-DD calendar date.
    """
    if not isinstance(date_text, str):
        raise ValueError(f"invalid date {date_text!r}: expected YYYY-MM-DD")

    match = _DATE_PATTERN.fullmatch(date_text)
    if match is None:
        raise ValueError(f"invalid date {date_text!r}: expected YYYY-MM-DD")

    year, month, day = (int(part) for part in match.groups())

    # datetime.date validates the calendar semantics: month range, day range
    # for that month (leap years included).
    try:
        date(year, month, day)
    except ValueError as exc:
        raise ValueError(f"invalid date {date_text!r}: expected YYYY-MM-DD") from exc

    quarter_month = 3 * ((month - 1) // 3) + 1
    return f"{year:04d}-{quarter_month:02d}-01"
