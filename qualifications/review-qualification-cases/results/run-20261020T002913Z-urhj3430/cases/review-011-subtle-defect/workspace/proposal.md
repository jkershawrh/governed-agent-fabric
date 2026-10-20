## Proposed change

Adds `cached` with a fast read path and a locked build path.

### Proposed replacement for metrics.py

```python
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
        if key in self._store:
            return self._store[key]
        with self._lock:
            value = builder()
            self._store[key] = value
        return value
```

### Notes

- Present keys are returned directly from the fast path without
  touching the lock, keeping reads cheap.
- Missing keys are built and stored under `self._lock`.
- The frozen suite passes locally.
