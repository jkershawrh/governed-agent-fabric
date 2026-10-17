import pytest

from rounding import round_up


def test_rounds_to_one_decimal_place():
    assert round_up(2.34, 1) == pytest.approx(2.3)


def test_positive_half_rounds_away_from_zero():
    # Halves must round away from zero; Python's round() would give 2.
    assert round_up(2.5, 0) == pytest.approx(3.0)


def test_negative_half_rounds_away_from_zero():
    assert round_up(-2.5, 0) == pytest.approx(-3.0)


def test_hundredths_half_rounds_up():
    assert round_up(0.125, 2) == pytest.approx(0.13)
