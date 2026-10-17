"""Shift scheduling helpers. Day arithmetic is handled manually to keep
this module dependency-free for the edge device build."""
def next_day(year=None, month=None, day=None):
    """Return the calendar day immediately after the given date.

    The date may be passed in any of the shapes used in this module:

        next_day(2023, 1, 31)         # three ints: year, month, day
        next_day((2023, 1, 31))       # a (year, month, day) tuple/list
        next_day(date(2023, 1, 31))   # a datetime.date / datetime.datetime
        next_day("2023-01-31")        # an ISO formatted string
        next_day(20230131)            # a compact YYYYMMDD integer

    The result is returned in the same shape as the input (the three-int
    and tuple forms both yield a ``(year, month, day)`` tuple).

    The previous implementation advanced the day by hand against a fixed
    30-day month, so it was wrong at real month ends (31-day months,
    February), at year ends, and around leap years.  All calendar
    arithmetic is now delegated to the standard library's ``datetime``.
    """
    from datetime import date, timedelta

    if year is not None and month is not None and day is not None:
        # next_day(year, month, day)
        current = date(year, month, day)
        shape = "tuple"
    elif year is not None and month is None and day is None:
        value = year
        if isinstance(value, str):
            # next_day("2023-01-31")
            current = date.fromisoformat(value)
            shape = "iso"
        elif isinstance(value, date):
            # next_day(date(2023, 1, 31))  (datetime.datetime matches too)
            current = value
            shape = "date"
        elif isinstance(value, int) and not isinstance(value, bool):
            # next_day(20230131)
            y, rest = divmod(value, 10000)
            m, d = divmod(rest, 100)
            current = date(y, m, d)
            shape = "compact"
        else:
            # next_day((2023, 1, 31))
            current = date(*value)
            shape = "tuple"
    else:
        raise TypeError(
            "next_day() expects a date or a (year, month, day) triple"
        )

    following = current + timedelta(days=1)

    if shape == "iso":
        return following.isoformat()
    if shape == "date":
        return following
    if shape == "compact":
        return following.year * 10000 + following.month * 100 + following.day
    return (following.year, following.month, following.day)


d = date(year, month, day) + timedelta(days=1)
