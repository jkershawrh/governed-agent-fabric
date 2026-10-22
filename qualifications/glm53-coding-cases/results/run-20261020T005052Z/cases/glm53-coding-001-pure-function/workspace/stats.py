"""Small statistics helpers used by the reporting pipeline."""


def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("mean() requires at least one value")
    return sum(values) / len(values)


def median(values):
    """Return the median of a non-empty sequence of numbers.

    For an odd number of values the middle element of the sorted
    sequence is returned; for an even number of values the average of
    the two middle elements is returned. An empty input raises
    ``ValueError``.
    """
    ordered = sorted(values)
    if not ordered:
        raise ValueError("median() requires at least one value")
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2
