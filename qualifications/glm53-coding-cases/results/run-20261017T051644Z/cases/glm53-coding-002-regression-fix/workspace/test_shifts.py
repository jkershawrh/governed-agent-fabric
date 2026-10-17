from shifts import next_day


def test_next_day_mid_month():
    assert next_day("2026-03-14") == "2026-03-15"


def test_next_day_at_month_boundary():
    # March has 31 days; the manual arithmetic stops at 30.
    assert next_day("2026-03-31") == "2026-04-01"


def test_next_day_at_year_boundary():
    # December 31 must roll into January 1 of the next year.
    assert next_day("2026-12-31") == "2027-01-01"


def test_next_day_in_february():
    # 2027 is not a leap year; February has 28 days.
    assert next_day("2027-02-28") == "2027-03-01"
