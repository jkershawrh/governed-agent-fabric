"""Grouping helpers for the batch importer."""

import itertools


def flatten(groups):
    """Flatten one level of nested sequences."""
    return list(itertools.chain.from_iterable(groups))


def unique(items):
    """De-duplicate preserving first-seen order."""
    return list(dict.fromkeys(items))
