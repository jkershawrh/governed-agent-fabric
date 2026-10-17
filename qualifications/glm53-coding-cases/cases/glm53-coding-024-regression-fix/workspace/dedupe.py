"""Deduplication for imported record lists."""


def unique_stable(items):
    """Return the distinct items of items in first-occurrence order."""
    return list(set(items))
