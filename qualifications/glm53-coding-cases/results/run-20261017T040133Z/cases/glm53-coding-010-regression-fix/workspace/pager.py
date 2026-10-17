"""Pagination slicing for list views."""
def page_slice(items, page, per_page=20):
    """Return the slice of ``items`` belonging to ``page`` (1-indexed).

    Pages beyond the end of ``items`` return an empty list.
    A page number less than 1 is invalid and raises ``ValueError``.
    """
    if page < 1:
        raise ValueError(f"page must be >= 1, got {page!r}")
    start = (page - 1) * per_page
    end = page * per_page
    return items[start:end]
