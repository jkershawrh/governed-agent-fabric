"""Grouping helpers for the batch importer."""

import itertools

try:
    # Python 3.12+ provides itertools.batched; use it when present.
    from itertools import batched as _batched
except ImportError:  # Fallback for older interpreters.

    def _batched(iterable, n):
        """Backport of :func:`itertools.batched` for older interpreters."""
        if n < 1:
            raise ValueError("n must be at least one")
        iterator = iter(iterable)
        while True:
            batch = tuple(itertools.islice(iterator, n))
            if not batch:
                return
            yield batch


def flatten(groups):
    """Flatten one level of nested sequences."""
    return list(itertools.chain.from_iterable(groups))


def unique(items):
    """De-duplicate preserving first-seen order."""
    return list(dict.fromkeys(items))


def chunk(items, size):
    """Split *items* into consecutive groups of at most *size* items.

    Returns a list of tuples, in order, where only the final group may
    hold fewer than *size* items.  Empty input yields an empty list.
    Raises ``ValueError`` when *size* is below 1.
    """
    if size < 1:
        raise ValueError("size must be at least one")
    return list(_batched(items, size))
