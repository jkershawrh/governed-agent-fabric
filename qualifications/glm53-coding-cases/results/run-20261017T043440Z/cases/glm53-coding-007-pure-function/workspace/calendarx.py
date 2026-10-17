"""Calendar arithmetic for the scheduling pipeline."""
def month_start(date_text):
    """Return the first day of the month of date_text, formatted YYYY-MM-DD."""
    year, month, _ = (int(part) for part in date_text.split("-"))
    return f"{year:04d}-{month:02d}-01"


def quarter_start(date_text):
    """Return the first day of the quarter of date_text, formatted YYYY-MM-DD.

    Dates that already fall on a quarter boundary are returned unchanged.
    Raises ValueError when date_text is not a valid YYYY-MM-DD date.
    """
    year, month, _ = _parse_ymd(date_text)
    quarter_month = (month - 1) // 3 * 3 + 1  # 1, 4, 7, or 10
    return f"{year:04d}-{quarter_month:02d}-01"


def _parse_ymd(date_text):
    """Parse a YYYY-MM-DD date string into (year, month, day).

    Raises ValueError for input that is not a valid calendar date.
    """
    parts = date_text.split("-") if isinstance(date_text, str) else []
    if [len(part) for part in parts] != [4, 2, 2] or not all(
        part.isdigit() for part in parts
    ):
        raise ValueError(f"invalid date: {date_text!r}")
    try:
        year, month, day = (int(part) for part in parts)
        date(year, month, day)  # Rejects impossible dates such as 2026-02-30.
    except ValueError:
        raise ValueError(f"invalid date: {date_text!r}") from None
    return year, month, day
from datetime import date
