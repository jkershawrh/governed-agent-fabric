"""Grouping helpers for record pipelines."""


def first_or_none(items, predicate):
    """Return the first item for which predicate is true, or None."""
    for item in items:
        if predicate(item):
            return item
    return None


def index_by(items, key):
    """Return a dict mapping key(item) to item for each item in items.

    Later items overwrite earlier ones when they share a key.
    Returns an empty dict for empty input.
    """
    return {key(item): item for item in items}
