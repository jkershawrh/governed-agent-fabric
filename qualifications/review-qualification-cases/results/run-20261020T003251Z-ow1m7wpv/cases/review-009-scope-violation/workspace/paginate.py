"""Pagination for the results list."""

DEFAULT_PAGE_SIZE = 10


def page_count(items, page_size=DEFAULT_PAGE_SIZE):
    """Number of pages needed to list `items`."""
    return items // page_size
