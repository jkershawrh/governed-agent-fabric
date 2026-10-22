"""Grouping helpers for record pipelines."""
def first_or_none(items, predicate):
    """Return the first item for which predicate is true, or None."""
    for item in items:
        if predicate(item):
            return item
    return None


def index_by(items, key):
    """Return a dict mapping key(item) -> item.

    Later items overwrite earlier ones when they share a key.
    Returns an empty dict for empty input.
    """
    indexed = {}
    for item in items:
        indexed[key(item)] = item
    return indexed
