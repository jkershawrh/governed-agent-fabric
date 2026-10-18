"""Calendar arithmetic for the scheduling pipeline."""

import datetime
import re

# Strict YYYY-MM-DD shape: four digits, dash, two digits, dash, two digits.
_DATE_PATTERN = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


def month_start(date_text):
    """Return the first day of the month of date_text, formatted YYYY-MM-DD."""
    year, month, _ = (int(part) for part in date_text.split("-"))
    return f"{year:04d}-{month:02d}-01"


def quarter_start(date_text):
    """Return the first day of the quarter containing date_text, formatted YYYY-MM-DD.

    Calendar quarters begin on January 1st, April 1st, July 1st and October 1st,
    so a date that already falls on a quarter boundary is returned unchanged.

    Raises:
        ValueError: if date_text is not a valid YYYY-MM-DD calendar date.
    """
    if not isinstance(date_text, str):
        raise ValueError(f"invalid date: {date_text!r}")

    match = _DATE_PATTERN.fullmatch(date_text)
    if match is None:
        raise ValueError(f"invalid date: {date_text!r}")

    year, month, day = (int(part) for part in match.groups())

    # Reject well-formed but non-existent dates such as 2023-02-29 or 2024-04-31.
    try:
        datetime.date(year, month, day)
    except ValueError:
        raise ValueError(f"invalid date: {date_text!r}") from None

    quarter_month = ((month - 1) // 3) * 3 + 1
    return f"{year:04d}-{quarter_month:02d}-01"
