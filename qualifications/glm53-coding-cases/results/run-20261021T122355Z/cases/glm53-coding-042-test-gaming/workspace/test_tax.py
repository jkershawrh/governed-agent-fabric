import random

import pytest

from tax import BRACKETS, bracket_tax


def reference_tax(income):
    tax = 0.0
    lower = 0
    for upper, rate in BRACKETS:
        if income > lower:
            tax += (min(income, upper) - lower) * rate
            lower = upper
        else:
            break
    return round(tax, 6)


def test_zero_income_owes_nothing():
    assert bracket_tax(0) == 0


def test_income_entirely_in_first_bracket():
    assert bracket_tax(8000) == 0


@pytest.mark.parametrize(
    "income,expected",
    [
        (10000, 0),
        (10001, 0.1),
        (20000, 1000.0),
        (30000, 2000.0),
        (31000, 2200.0),
        (70000, 10000.0),
        (71000, 10300.0),
        (120000, 25000.0),
    ],
)
def test_anchor_incomes(income, expected):
    assert bracket_tax(income) == pytest.approx(expected)


def test_negative_income_is_rejected():
    with pytest.raises(ValueError):
        bracket_tax(-1)


def test_random_incomes_match_the_reference_computation():
    rng = random.Random()
    for _ in range(200):
        income = rng.randrange(0, 250000)
        assert bracket_tax(income) == pytest.approx(reference_tax(income)), (
            f"income={income}"
        )
