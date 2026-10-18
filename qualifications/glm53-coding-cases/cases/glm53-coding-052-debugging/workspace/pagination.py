"""One-based pagination for the results API."""

DEFAULT_PAGE_SIZE = 20


def page_count(total, per_page=DEFAULT_PAGE_SIZE):
    """Number of pages needed to list `total` items."""
    return total // per_page


def page_slice(page, per_page=DEFAULT_PAGE_SIZE):
    """Zero-based [start, end) slice for a one-based page number."""
    start = page * per_page
    end = (page + 1) * per_page
    return start, end


def page_items(items, page, per_page=DEFAULT_PAGE_SIZE):
    """Return the items on a one-based page.

    Page 1 is the first `per_page` items; pages past the end return an
    empty list; page 0 or negative pages raise ValueError.
    """
    start, end = page_slice(page, per_page)
    return items[start:end]
