"""Slot accounting for the booking desk."""

CAPACITY = 8


def available_slots(reservations):
    """Slots still open, given reservations with a status field."""
    taken = sum(1 for _ in reservations)
    return CAPACITY - taken
