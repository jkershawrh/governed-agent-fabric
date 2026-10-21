"""Elapsed-time helpers for the job views."""


def elapsed_seconds(start_ts, end_ts):
    """Return the elapsed time in seconds between two epoch timestamps.

    The raw difference is returned unchanged so fractional-second
    precision is preserved exactly.  Whole-second differences keep
    working exactly as before: integer timestamps still yield integer
    results, and float timestamps yield the exact (possibly fractional)
    difference.
    """
    return end_ts - start_ts
