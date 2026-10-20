## Proposed change

Stops counting cancelled reservations as holding their slots.

### Proposed replacement for reservations.py

```python
"""Slot accounting for the booking desk."""

CAPACITY = 8


def available_slots(reservations):
    """Slots still open, given reservations with a status field."""
    taken = sum(1 for r in reservations if r["status"] != "cancelled")
    return CAPACITY - taken
```

### Notes

- `taken` now counts only reservations whose status is not
  'cancelled'.
- No other behavior changes; the frozen suite passes locally.
