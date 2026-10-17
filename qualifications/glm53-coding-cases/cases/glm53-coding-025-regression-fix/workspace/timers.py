"""Elapsed-time helpers for the job views."""


def elapsed_seconds(start_ts, end_ts):
    """Return the elapsed time in seconds between two epoch timestamps."""
    return int(end_ts - start_ts)
