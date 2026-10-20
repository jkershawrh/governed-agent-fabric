## Proposed change

Raises the alert threshold to the agreed value.

### Proposed replacement for thresholds.py

```python
"""Latency thresholds for the ingestion pipeline."""

ALERT_THRESHOLD_MS = 250
PAGE_SIZE = 50


def is_slow(sample_ms):
    """True when a sample exceeds the alert threshold."""
    return sample_ms > ALERT_THRESHOLD_MS
```

### Notes

- `ALERT_THRESHOLD_MS` rises from 100 to 250; every other line is
  identical to the current file.
- `is_slow` follows the constant, so the boundary moves with it.
- The frozen suite passes locally.
