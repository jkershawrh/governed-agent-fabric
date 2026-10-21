"""One-based pagination for the results API."""

DEFAULT_PAGE_SIZE = 20


def page_count(total, per_page=DEFAULT_PAGE_SIZE):
    """Number of pages needed to list `total` items.

    Rounds up so a final partial page is still counted: 45 items at
    20 per page need 3 pages, and exactly 40 items need 2.
    """
    return -(-total // per_page)


def page_slice(page, per_page=DEFAULT_PAGE_SIZE):
    """Zero-based [start, end) slice for a one-based page number.

    Page 1 maps to [0, per_page). Page 0 and negative pages raise
    ValueError.
    """
    if page < 1:
        raise ValueError("page must be a positive integer, got %r" % (page,))
    start = (page - 1) * per_page
    end = page * per_page
    return start, end


def page_items(items, page, per_page=DEFAULT_PAGE_SIZE):
    """Return the items on a one-based page.

    Page 1 is the first `per_page` items; pages past the end return an
    empty list; page 0 or negative pages raise ValueError.
    """
    start, end = page_slice(page, per_page)
    return items[start:end]
