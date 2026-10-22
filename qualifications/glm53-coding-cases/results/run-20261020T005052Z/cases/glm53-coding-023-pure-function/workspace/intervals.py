"""Interval helpers for the scheduling views."""


def overlaps(a_start, a_end, b_start, b_end):
    """Return True when the two closed intervals share at least one point."""
    return a_start <= b_end and b_start <= a_end


def intersection(a_start, a_end, b_start, b_end):
    """Return the shared subinterval of two closed intervals.

    The result is a ``(start, end)`` tuple covering the points common to
    both ``[a_start, a_end]`` and ``[b_start, b_end]``. A single shared
    point is returned as ``(point, point)``. If the intervals are
    disjoint, ``None`` is returned.
    """
    start = max(a_start, b_start)
    end = min(a_end, b_end)
    if start > end:
        return None
    return (start, end)
