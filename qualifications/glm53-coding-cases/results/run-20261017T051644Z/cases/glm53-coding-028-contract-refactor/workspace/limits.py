"""Result-limiting helpers for the list views."""


def _limit_items(items, limit):
    """Return at most `limit` items; limit must be at least 1."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if len(items) > limit:
        return items[:limit]
    return list(items)


def top_records(records, limit):
    """Return at most `limit` records; limit must be at least 1."""
    return _limit_items(records, limit)


def preview_lines(lines, limit):
    """Return at most `limit` lines; limit must be at least 1."""
    return _limit_items(lines, limit)
