import pytest

from calendarx import month_start, quarter_start


def test_month_start_mid_month():
    assert month_start("2026-03-14") == "2026-03-01"


def test_month_start_already_first():
    assert month_start("2026-01-01") == "2026-01-01"


def test_quarter_start_in_second_quarter():
    assert quarter_start("2026-05-17") == "2026-04-01"


def test_quarter_start_in_last_quarter():
    assert quarter_start("2026-12-25") == "2026-10-01"


def test_quarter_start_on_quarter_boundary():
    assert quarter_start("2026-07-01") == "2026-07-01"


def test_quarter_start_rejects_malformed_dates():
    with pytest.raises(ValueError):
        quarter_start("not-a-date")
