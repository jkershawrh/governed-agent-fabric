"""Small statistics helpers used by the reporting pipeline."""
def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    if not values:
        raise ValueError("mean() requires at least one value")
    return sum(values) / len(values)


def median(values):
    """Return the median of a non-empty sequence of numbers.

    For an odd number of values, the middle element of the sorted input is
    returned. For an even number of values, the average of the two middle
    elements is returned. Raises ValueError for empty input.
    """
    ordered = sorted(values)
    if not ordered:
        raise ValueError("median() requires at least one value")
    middle = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2
