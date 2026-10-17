"""Pagination slicing for list views."""


def page_slice(items, page, size):
    """Return the items on the 1-based page number `page` of `size` items each.

    Pages beyond the end return an empty list; page and size must be positive.
    """
    if page < 1:
        raise ValueError(f"page must be a positive integer, got {page!r}")
    if size < 1:
        raise ValueError(f"size must be a positive integer, got {size!r}")
    start = (page - 1) * size
    end = start + size
    if end > len(items):
        end = len(items)
    return items[start:end]
