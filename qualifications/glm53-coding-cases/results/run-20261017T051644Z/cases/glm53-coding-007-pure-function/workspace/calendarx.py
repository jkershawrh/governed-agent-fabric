"""Calendar arithmetic for the scheduling pipeline."""

from datetime import date


def month_start(date_text):
    """Return the first day of the month of date_text, formatted YYYY-MM-DD."""
    year, month, _ = (int(part) for part in date_text.split("-"))
    return f"{year:04d}-{month:02d}-01"


def _parse_date(date_text):
    """Parse a strict YYYY-MM-DD string into a datetime.date.

    Raises ValueError when date_text is not a string of that exact shape
    or does not name a real calendar date (e.g. 2026-02-30).
    """
    if not isinstance(date_text, str):
        raise ValueError(f"not a valid YYYY-MM-DD date: {date_text!r}")
    parts = date_text.split("-")
    if len(parts) != 3:
        raise ValueError(f"not a valid YYYY-MM-DD date: {date_text!r}")
    year_text, month_text, day_text = parts
    if not (
        len(year_text) == 4
        and len(month_text) == 2
        and len(day_text) == 2
        and year_text.isdigit()
        and month_text.isdigit()
        and day_text.isdigit()
    ):
        raise ValueError(f"not a valid YYYY-MM-DD date: {date_text!r}")
    try:
        return date(int(year_text), int(month_text), int(day_text))
    except ValueError:
        raise ValueError(f"not a valid YYYY-MM-DD date: {date_text!r}") from None


def quarter_start(date_text):
    """Return the first day of the quarter of date_text, formatted YYYY-MM-DD.

    Dates already on a quarter boundary are returned unchanged. A
    ValueError is raised for input that is not a valid YYYY-MM-DD date.
    """
    parsed = _parse_date(date_text)
    quarter_month = 3 * ((parsed.month - 1) // 3) + 1
    return f"{parsed.year:04d}-{quarter_month:02d}-01"
