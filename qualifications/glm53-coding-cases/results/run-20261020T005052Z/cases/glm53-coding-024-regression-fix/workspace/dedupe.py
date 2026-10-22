"""Deduplication for imported record lists."""


def unique_stable(items):
    """Return the distinct items of items in first-occurrence order."""
    seen = set()
    seen_unhashable = []
    result = []
    for item in items:
        try:
            if item in seen:
                continue
            seen.add(item)
        except TypeError:
            # Item cannot be hashed (e.g. a dict or list record); fall back
            # to an equality-based scan so it is still deduplicated.
            if item in seen_unhashable:
                continue
            seen_unhashable.append(item)
        result.append(item)
    return result
