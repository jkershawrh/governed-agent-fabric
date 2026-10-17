"""Grouping helpers for record pipelines."""
def first_or_none(items, predicate):
    """Return the first item for which predicate is true, or None."""
    for item in items:
        if predicate(item):
            return item
    return None


def index_by(items, key):
    """Return a dict mapping ``key(item)`` to ``item`` for each item in ``items``.

    When multiple items produce the same key, the later item overwrites
    the earlier one. Empty input yields an empty dict.
    """
    return {key(item): item for item in items}
