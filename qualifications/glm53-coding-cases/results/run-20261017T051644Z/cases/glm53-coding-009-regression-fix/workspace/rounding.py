"""Numeric rounding for the billing pipeline."""

from decimal import Decimal, ROUND_HALF_UP


def round_up(value, places):
    """Round value to places decimals, with halves rounded away from zero.

    The built-in round() breaks exact ties towards the nearest even integer
    (banker's rounding), so round(2.5) == 2 and round(0.125 * 100) == 12.
    Decimal.to_integral_value() with ROUND_HALF_UP breaks ties away from
    zero instead, and leaves every non-tie value with the same result
    round() produced before.
    """
    factor = 10 ** places
    scaled = value * factor
    # Decimal(scaled) is the exact binary value of the scaled float, so this
    # only changes how exact halves are resolved (they now go away from zero).
    rounded = Decimal(scaled).to_integral_value(rounding=ROUND_HALF_UP)
    return float(rounded) / factor
