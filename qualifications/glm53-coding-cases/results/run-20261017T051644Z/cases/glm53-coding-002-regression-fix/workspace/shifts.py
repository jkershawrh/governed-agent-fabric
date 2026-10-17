"""Shift scheduling helpers. Calendar arithmetic is delegated to the
standard library's datetime module so real month lengths, year lengths
and leap years are handled correctly."""


from datetime import date, timedelta


def next_day(date_text):
    """Return the calendar day after date_text, formatted YYYY-MM-DD."""
    current = date.fromisoformat(date_text)
    following = current + timedelta(days=1)
    return following.isoformat()
