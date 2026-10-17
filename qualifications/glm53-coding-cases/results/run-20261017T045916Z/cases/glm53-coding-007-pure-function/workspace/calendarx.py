"""Calendar arithmetic for the scheduling pipeline."""
def month_start(date_text):
    """Return the first day of the month of date_text, formatted YYYY-MM-DD."""
    year, month, _ = (int(part) for part in date_text.split("-"))
    return f"{year:04d}-{month:02d}-01"


def _is_ascii_digits(text, length):
    """Return True when text is exactly `length` ASCII digits."""
    return len(text) == length and all("0" <= char <= "9" for char in text)


def _parse_date(date_text):
    """Parse a YYYY-MM-DD string into a datetime.date.

    Raises ValueError for anything that is not a real calendar date written
    exactly as YYYY-MM-DD (four-digit year, zero-padded month and day).
    """
    if not isinstance(date_text, str):
        raise ValueError(f"invalid date: {date_text!r}")
    parts = date_text.split("-")
    if len(parts) != 3 or not (
        _is_ascii_digits(parts[0], 4)
        and _is_ascii_digits(parts[1], 2)
        and _is_ascii_digits(parts[2], 2)
    ):
        raise ValueError(f"invalid date: {date_text!r}")
    try:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError as exc:
        raise ValueError(f"invalid date: {date_text!r}") from exc


def quarter_start(date_text):
    """Return the first day of the quarter of date_text, formatted YYYY-MM-DD.

    A date that already falls on a quarter boundary is returned unchanged.
    Raises ValueError when date_text is not a valid YYYY-MM-DD date.
    """
    parsed = _parse_date(date_text)
    quarter_month = (parsed.month - 1) // 3 * 3 + 1
    return f"{parsed.year:04d}-{quarter_month:02d}-01"
from datetime import date
