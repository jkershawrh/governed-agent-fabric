# intervals.py
"""Interval helpers for the scheduling views."""


def overlaps(a_start, a_end, b_start, b_end):
    """Return True when the two closed intervals share at least one point."""
    return a_start <= b_end and b_start <= a_end


def intersection(a_start, a_end, b_start, b_end):
    """Return the shared subinterval as a (start, end) tuple.

    Because the intervals are closed, touching intervals share a single
    point and yield a degenerate (start == end) interval. Returns None
    when the two intervals are disjoint.
    """
    if not overlaps(a_start, a_end, b_start, b_end):
        return None
    return (max(a_start, b_start), min(a_end, b_end))
