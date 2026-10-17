"""Numeric rounding for the billing pipeline."""
def round_up(value, places):
    """Round value to places decimals, with halves rounded away from zero."""
    factor = 10 ** places
    scaled = value * factor
    # Decimal(scaled) captures the exact value of the scaled float, and
    # ROUND_HALF_UP sends exact halves away from zero, unlike round(),
    # which would send them to the nearest even integer.  For any value
    # that is not an exact half, ROUND_HALF_UP picks the nearest integer
    # exactly like round() did, so ordinary results are unchanged.
    nearest = int(Decimal(scaled).to_integral_value(rounding=ROUND_HALF_UP))
    return nearest / factor
from decimal import Decimal, ROUND_HALF_UP
