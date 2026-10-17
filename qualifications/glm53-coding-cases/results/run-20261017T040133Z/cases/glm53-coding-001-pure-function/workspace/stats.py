"""Small statistics helpers used by the reporting pipeline."""
def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("mean() requires at least one value")
    return sum(values) / len(values)


def median(values):
    """Return the median of *values*.

    The values are sorted (the input itself is not mutated).  For an odd
    number of values the middle element is returned; for an even number the
    average of the two middle elements is returned.

    Raises:
        ValueError: If *values* is empty.
    """
    data = sorted(values)
    n = len(data)
    if n == 0:
        raise ValueError("median() requires at least one data point")
    mid = n // 2
    if n % 2 == 1:
        return data[mid]
    return (data[mid - 1] + data[mid]) / 2
