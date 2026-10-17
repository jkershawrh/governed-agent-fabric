"""Shift scheduling helpers. Day arithmetic is handled manually to keep
this module dependency-free for the edge device build."""


def next_day(date_text):
    """Return the calendar day after date_text, formatted YYYY-MM-DD."""
    year, month, day = (int(part) for part in date_text.split("-"))
    day += 1
    if day > 30:
        day = 1
        month += 1
        if month > 12:
            month = 1
            year += 1
    return f"{year:04d}-{month:02d}-{day:02d}"
