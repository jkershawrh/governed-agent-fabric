"""One-based pagination for the results API."""

DEFAULT_PAGE_SIZE = 20


def page_count(total, per_page=DEFAULT_PAGE_SIZE):
    """Number of pages needed to list `total` items.

    Rounds up so a final partial page is still counted: 45 items at 20
    per page span 3 pages. Zero items need zero pages.
    """
    return -(-total // per_page)


def page_slice(page, per_page=DEFAULT_PAGE_SIZE):
    """Zero-based [start, end) slice for a one-based page number.

    Page 1 maps to [0, per_page). Page 0 or negative pages raise
    ValueError, because pages are one-based.
    """
    if page < 1:
        raise ValueError(
            "page must be >= 1 (page 1 is the first page), got %r" % (page,)
        )
    start = (page - 1) * per_page
    end = start + per_page
    return start, end


def page_items(items, page, per_page=DEFAULT_PAGE_SIZE):
    """Return the items on a one-based page.

    Page 1 is the first `per_page` items; pages past the end return an
    empty list; page 0 or negative pages raise ValueError.
    """
    start, end = page_slice(page, per_page)
    return items[start:end]
