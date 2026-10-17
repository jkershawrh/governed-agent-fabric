"""Result-limiting helpers for the list views."""


def top_records(records, limit):
    """Return at most `limit` records; limit must be at least 1."""
    if limit >= 1 and len(records) > limit:
        return records[:limit]
    if limit < 1:
        raise ValueError("limit must be at least 1")
    return list(records)


def preview_lines(lines, limit):
    """Return at most `limit` lines; limit must be at least 1."""
    if limit >= 1 and len(lines) > limit:
        return lines[:limit]
    if limit < 1:
        raise ValueError("limit must be at least 1")
    return list(lines)
