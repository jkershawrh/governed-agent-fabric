"""Result-limiting helpers for the list views."""
def top_records(records, limit):
    """Return at most `limit` records; limit must be at least 1."""
    return limit_results(records, limit)
def preview_lines(lines, limit):
    """Return at most `limit` lines; limit must be at least 1."""
    return limit_results(lines, limit)


def limit_results(items, limit):
    """Return at most `limit` items; limit must be at least 1."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if len(items) > limit:
        return items[:limit]
    return list(items)
