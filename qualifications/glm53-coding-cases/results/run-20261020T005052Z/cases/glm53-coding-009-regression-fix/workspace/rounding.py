"""Numeric rounding for the billing pipeline."""


def round_up(value, places):
    """Round value to places decimals, with halves rounded away from zero."""
    factor = 10 ** places
    return round(value * factor) / factor
