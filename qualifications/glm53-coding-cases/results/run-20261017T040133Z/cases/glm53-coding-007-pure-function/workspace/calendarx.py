"""Calendar arithmetic for the scheduling pipeline."""
def month_start(date_text):
    """Return the first day of the month of date_text, formatted YYYY-MM-DD."""
    year, month, _ = (int(part) for part in date_text.split("-"))
    return f"{year:04d}-{month:02d}-01"


_YYYY_MM_DD = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def quarter_start(date_text):
    """Return the first day of the quarter containing ``date_text``.

    ``date_text`` must be a valid calendar date written as ``YYYY-MM-DD``.
    The result is returned in the same ``YYYY-MM-DD`` format. Dates that
    already fall on a quarter boundary (Jan 1, Apr 1, Jul 1, Oct 1) are
    returned unchanged.

    Raises:
        ValueError: if ``date_text`` is not a valid ``YYYY-MM-DD`` date.
    """
    if not isinstance(date_text, str):
        raise ValueError(
            "quarter_start() expected a YYYY-MM-DD date string, got %r"
            % (date_text,)
        )

    if not _YYYY_MM_DD.fullmatch(date_text):
        raise ValueError(
            "invalid date %r: expected YYYY-MM-DD format" % (date_text,)
        )

    try:
        # strptime performs the real calendar validation
        # (month 1-12, day valid for month/year, leap years, ...).
        parsed = _datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(
            "invalid date %r: not a valid calendar date" % (date_text,)
        )

    # Map the month to the first month of its quarter:
    #   1-3 -> 1, 4-6 -> 4, 7-9 -> 7, 10-12 -> 10
    quarter_month = ((parsed.month - 1) // 3) * 3 + 1
    return parsed.replace(month=quarter_month, day=1).isoformat()
import re
from datetime import datetime as _datetime
