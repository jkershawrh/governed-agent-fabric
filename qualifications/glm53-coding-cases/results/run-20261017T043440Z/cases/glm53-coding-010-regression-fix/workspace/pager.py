"""Pagination slicing for list views."""
def page_slice(items, page, size):
    """Return the items on the 1-based page number `page` of `size` items each.

    Pages beyond the end return an empty list; page and size must be positive.
    """
    if page < 1:
        raise ValueError("page must be a positive integer, got %r" % (page,))
    if size < 1:
        raise ValueError("size must be a positive integer, got %r" % (size,))
    start = (page - 1) * size
    end = start + size
    if end > len(items):
        end = len(items)
    return items[start:end]
