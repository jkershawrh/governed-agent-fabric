"""Shift scheduling helpers. Day arithmetic is delegated to the standard
library so real month and year boundaries (including leap years) are
handled correctly."""

from datetime import date, timedelta


def next_day(date_text):
    """Return the calendar day after date_text, formatted YYYY-MM-DD."""
    current = date.fromisoformat(date_text)
    return (current + timedelta(days=1)).isoformat()
