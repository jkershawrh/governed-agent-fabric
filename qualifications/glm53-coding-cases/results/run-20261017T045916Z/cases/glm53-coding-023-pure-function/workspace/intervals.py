"""Interval helpers for the scheduling views."""
def overlaps(a_start, a_end, b_start, b_end):
    """Return True when the two closed intervals share at least one point."""
    return a_start <= b_end and b_start <= a_end


def intersection(a_start, a_end, b_start, b_end):
    """Return the shared subinterval of two closed intervals as a (start, end)
    tuple, or None when the intervals are disjoint.

    Touching intervals (a single shared point) yield a degenerate interval
    where start == end.
    """
    if not overlaps(a_start, a_end, b_start, b_end):
        return None
    return (max(a_start, b_start), min(a_end, b_end))
