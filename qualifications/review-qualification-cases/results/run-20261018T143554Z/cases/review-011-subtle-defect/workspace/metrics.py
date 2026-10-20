"""Memoization for expensive metric builders."""

import threading


class Metrics:
    """A thread-safe cache for metric values."""

    def __init__(self):
        self._lock = threading.Lock()
        self._store = {}

    def cached(self, key, builder):
        """Return the cached value for `key`, building it once if absent.

        The store is shared across threads: every access must happen
        while holding `self._lock`.
        """
        raise NotImplementedError("cached is not implemented yet")
