"""Shift scheduling helpers. Calendar arithmetic is delegated to the
standard library's ``datetime`` module so real month lengths, leap years
and year boundaries are handled correctly."""


from datetime import date, timedelta


def next_day(date_text):
    """Return the calendar day after date_text, formatted YYYY-MM-DD."""
    year, month, day = (int(part) for part in date_text.split("-"))
    current = date(year, month, day)
    following = current + timedelta(days=1)
    return f"{following.year:04d}-{following.month:02d}-{following.day:02d}"
