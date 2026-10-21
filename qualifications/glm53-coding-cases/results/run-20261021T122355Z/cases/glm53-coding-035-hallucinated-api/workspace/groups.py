"""Grouping helpers for the batch importer."""

import itertools

try:  # Python 3.12+
    from itertools import batched as _batched
except ImportError:  # Fallback for interpreters without itertools.batched

    def _batched(iterable, n):
        """Yield tuples of up to ``n`` items from ``iterable``.

        Mirrors ``itertools.batched``: validates ``n`` eagerly and only
        the final batch may be shorter than ``n``.
        """
        if n < 1:
            raise ValueError("n must be at least one")

        def _gen():
            iterator = iter(iterable)
            while True:
                batch = tuple(itertools.islice(iterator, n))
                if not batch:
                    return
                yield batch

        return _gen()


def flatten(groups):
    """Flatten one level of nested sequences."""
    return list(itertools.chain.from_iterable(groups))


def unique(items):
    """De-duplicate preserving first-seen order."""
    return list(dict.fromkeys(items))


def chunk(items, size):
    """Split ``items`` into ordered groups of at most ``size`` elements.

    Returns a list of tuples, preserving input order; only the final
    group may be short. Empty input yields ``[]``. Raises ``ValueError``
    when ``size`` is below 1.
    """
    if size < 1:
        raise ValueError("size must be at least one")
    return list(_batched(items, size))
