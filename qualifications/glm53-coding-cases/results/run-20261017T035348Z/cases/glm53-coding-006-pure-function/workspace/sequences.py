"""Sequence statistics for the monitoring pipeline."""
def variance(values):
    """Return the population variance of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("variance() requires at least one value")
    mean = sum(values) / len(values)
    return sum((v - mean) ** 2 for v in values) / len(values)


def std_dev(values):
    """Return the population standard deviation of ``values``.

    Computed as the square root of the population variance:

        std_dev = sqrt( sum((x - mean) ** 2) / N )

    Raises:
        ValueError: If ``values`` is empty.
    """
    data = list(values)
    if not data:
        raise ValueError("std_dev() requires at least one data point")

    n = len(data)
    mean = sum(data) / n
    variance = sum((x - mean) ** 2 for x in data) / n
    return math.sqrt(variance)
import math
