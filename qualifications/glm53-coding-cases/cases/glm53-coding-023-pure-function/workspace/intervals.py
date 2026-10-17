"""Interval helpers for the scheduling views."""


def overlaps(a_start, a_end, b_start, b_end):
    """Return True when the two closed intervals share at least one point."""
    return a_start <= b_end and b_start <= a_end
