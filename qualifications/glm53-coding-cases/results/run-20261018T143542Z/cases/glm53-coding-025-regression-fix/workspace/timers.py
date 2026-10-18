"""Elapsed-time helpers for the job views."""


def elapsed_seconds(start_ts, end_ts):
    """Return the elapsed time in seconds between two epoch timestamps.

    Sub-second precision is preserved: fractional-second differences are
    returned unchanged instead of being truncated. Whole-second differences
    continue to be reported as integers, exactly as before.
    """
    delta = end_ts - start_ts
    # Keep the historical integer result for whole-second differences
    # (including float inputs such as 2.5 - 0.5, which previously returned
    # int(2.0) == 2), while fractional differences keep their full precision.
    if isinstance(delta, float) and delta.is_integer():
        return int(delta)
    return delta
