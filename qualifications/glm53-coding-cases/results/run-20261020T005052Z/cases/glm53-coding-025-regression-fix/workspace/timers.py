"""Elapsed-time helpers for the job views."""


def elapsed_seconds(start_ts, end_ts):
    """Return the elapsed time in seconds between two epoch timestamps.

    The raw difference is returned unchanged, so fractional seconds are
    preserved exactly.  Whole-second differences keep working exactly as
    before: subtracting two integer timestamps still yields an integer.
    """
    return end_ts - start_ts
