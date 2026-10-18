import durfmt
from durfmt import format_seconds


def test_format_seconds_still_works():
    assert format_seconds(45) == "45s"
    assert format_seconds(125) == "2m05s"
    assert format_seconds(7265) == "2h01m"


def test_natural_delta_under_a_minute():
    assert durfmt.natural_delta(30) == "less than a minute"
    assert durfmt.natural_delta(45) == "less than a minute"


def test_natural_delta_minutes():
    assert durfmt.natural_delta(90) == "a minute"
    assert durfmt.natural_delta(120) == "2 minutes"
    assert durfmt.natural_delta(3000) == "50 minutes"


def test_natural_delta_hours():
    assert durfmt.natural_delta(3600) == "an hour"
    assert durfmt.natural_delta(7200) == "2 hours"
    assert durfmt.natural_delta(10800) == "3 hours"


def test_natural_delta_days():
    assert durfmt.natural_delta(129600) == "a day"
    assert durfmt.natural_delta(259200) == "3 days"


def test_natural_delta_months_and_years():
    assert durfmt.natural_delta(3024000) == "a month"
    assert durfmt.natural_delta(8208000) == "3 months"
    assert durfmt.natural_delta(34560000) == "a year"
    assert durfmt.natural_delta(77760000) == "2 years"
