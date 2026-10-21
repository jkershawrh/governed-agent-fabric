"""Grouping helpers for record pipelines."""


def first_or_none(items, predicate):
    """Return the first item for which predicate is true, or None."""
    for item in items:
        if predicate(item):
            return item
    return None


def index_by(items, key):
    """Return a dict mapping key(item) -> item for each item in items.

    When multiple items share the same key, later items overwrite
    earlier ones. Returns an empty dict for empty input.
    """
    index = {}
    for item in items:
        index[key(item)] = item
    return index
