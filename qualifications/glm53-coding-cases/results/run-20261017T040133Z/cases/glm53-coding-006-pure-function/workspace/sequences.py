"""Sequence statistics for the monitoring pipeline."""
def variance(values):
    """Return the population variance of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("variance() requires at least one value")
    mean = sum(values) / len(values)
    return sum((v - mean) ** 2 for v in values) / len(values)


def std_dev(values):
    """Return the population standard deviation of ``values``.

    The population standard deviation is the square root of the
    population variance, i.e. the square root of::

        sum((x - mean) ** 2 for x in values) / len(values)

    Raises:
        ValueError: If ``values`` is empty.
    """
    if not values:
        raise ValueError("std_dev requires at least one data point")
    n = len(values)
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / n
    return math.sqrt(variance)
import math
