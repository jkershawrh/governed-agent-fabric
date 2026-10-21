from datetime import date

import pytest

import utils
from utils import days_ago, format_date


def test_format_date_still_works():
    assert format_date(date(2026, 10, 18)) == "2026-10-18"


def test_days_ago_still_works():
    assert days_ago(date(2026, 10, 16), reference=date(2026, 10, 18)) == 2


def test_parse_date_reads_iso_dates():
    assert utils.parse_date("2026-10-18") == date(2026, 10, 18)


def test_parse_date_round_trips_with_format_date():
    value = date(2024, 2, 29)
    assert utils.parse_date(format_date(value)) == value


def test_parse_date_rejects_garbage():
    with pytest.raises(ValueError):
        utils.parse_date("not a date")


def test_parse_date_rejects_datetime_with_time():
    with pytest.raises(ValueError):
        utils.parse_date("2026-10-18T09:30:00")
