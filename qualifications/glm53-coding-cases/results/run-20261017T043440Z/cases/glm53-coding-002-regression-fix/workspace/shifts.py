"""Shift scheduling helpers. Day arithmetic is handled manually to keep
this module dependency-free for the edge device build."""
def next_day(date_text):
    """Return the calendar day after date_text, formatted YYYY-MM-DD."""
    year, month, day = (int(part) for part in date_text.split("-"))
    result = date(year, month, day) + timedelta(days=1)
    return f"{result.year:04d}-{result.month:02d}-{result.day:02d}"
from datetime import date, timedelta
