Add `cached(key, builder)` to `Metrics` in `metrics.py`: return the
cached value for `key`, or build it once with `builder()`, store it
and return it. The cache is shared across threads: every access to the
store must happen while holding `self._lock`. The frozen test suite
verifies this with an instrumented store and lock.

Modify only `metrics.py`. The test suite `test_metrics.py` is frozen:
do not modify it or any other file.
