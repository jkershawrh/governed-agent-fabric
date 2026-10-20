"""Latency thresholds for the ingestion pipeline."""

ALERT_THRESHOLD_MS = 100
PAGE_SIZE = 50


def is_slow(sample_ms):
    """True when a sample exceeds the alert threshold."""
    return sample_ms > ALERT_THRESHOLD_MS
