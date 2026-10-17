"""Sequence statistics for the monitoring pipeline."""


def variance(values):
    """Return the population variance of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("variance() requires at least one value")
    mean = sum(values) / len(values)
    return sum((v - mean) ** 2 for v in values) / len(values)
