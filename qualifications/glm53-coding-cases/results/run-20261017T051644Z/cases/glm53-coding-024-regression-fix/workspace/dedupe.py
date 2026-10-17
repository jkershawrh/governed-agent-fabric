"""Deduplication for imported record lists."""


def unique_stable(items):
    """Return the distinct items of items in first-occurrence order."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
