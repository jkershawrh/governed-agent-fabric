"""Grouping helpers for record pipelines."""


def first_or_none(items, predicate):
    """Return the first item for which predicate is true, or None."""
    for item in items:
        if predicate(item):
            return item
    return None
