import pytest

from durations import humanize


def test_ninety_minutes_reads_one_hour_thirty():
    assert humanize(90) == "1h 30m"


def test_exact_hours_have_zero_minutes():
    assert humanize(120) == "2h 0m"


def test_zero_duration_is_rejected():
    with pytest.raises(ValueError):
        humanize(0)


def test_negative_duration_is_rejected():
    with pytest.raises(ValueError):
        humanize(-45)
