"""Small statistics helpers used by the reporting pipeline."""
def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("mean() requires at least one value")
    return sum(values) / len(values)


def median(values):
    """Return the median of *values*.

    Odd-length input returns the middle value of the sorted data;
    even-length input returns the average of the two middle values.
    Raises ValueError for empty input.
    """
    data = sorted(values)
    n = len(data)
    if n == 0:
        raise ValueError("no median for empty data")
    mid = n // 2
    if n % 2 == 1:
        return data[mid]
    return (data[mid - 1] + data[mid]) / 2
