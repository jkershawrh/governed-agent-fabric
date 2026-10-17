"""Sequence statistics for the monitoring pipeline."""
def variance(values):
    """Return the population variance of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("variance() requires at least one value")
    mean = sum(values) / len(values)
    return sum((v - mean) ** 2 for v in values) / len(values)


def std_dev(values):
    """Return the population standard deviation of a non-empty sequence.

    This is the square root of the population variance. Like ``variance``,
    it raises ``ValueError`` when given an empty sequence.
    """
    return math.sqrt(variance(values))
import math
