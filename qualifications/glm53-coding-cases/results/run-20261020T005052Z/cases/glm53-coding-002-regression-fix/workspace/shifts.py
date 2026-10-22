"""Shift scheduling helpers. Day arithmetic is delegated to the standard
library so real calendar boundaries (month lengths, leap years) are
handled correctly while keeping this module dependency-free apart from
the Python standard library."""

from datetime import date, timedelta


def next_day(date_text):
    """Return the calendar day after date_text, formatted YYYY-MM-DD."""
    year, month, day = (int(part) for part in date_text.split("-"))
    following = date(year, month, day) + timedelta(days=1)
    return f"{following.year:04d}-{following.month:02d}-{following.day:02d}"
