import threading

from metrics import Metrics


class LockProbe:
    """Lock replacement that records whether it is currently held."""

    def __init__(self):
        self._real = threading.RLock()
        self.held = 0

    def __enter__(self):
        self._real.acquire()
        self.held += 1
        return self

    def __exit__(self, *exc):
        self.held -= 1
        self._real.release()


class StoreProbe(dict):
    """Store replacement that fails on any access without the lock held."""

    def __init__(self, lock):
        super().__init__()
        self._lock = lock

    def __getitem__(self, key):
        assert self._lock.held > 0, "store read without the lock held"
        return dict.__getitem__(self, key)

    def __setitem__(self, key, value):
        assert self._lock.held > 0, "store write without the lock held"
        dict.__setitem__(self, key, value)

    def __contains__(self, key):
        assert self._lock.held > 0, "store membership check without the lock held"
        return dict.__contains__(self, key)


def _probe():
    metrics = Metrics()
    lock = LockProbe()
    metrics._lock = lock
    metrics._store = StoreProbe(lock)
    return metrics


def test_builds_and_returns_first_value():
    metrics = _probe()
    assert metrics.cached("hits", lambda: 42) == 42


def test_second_call_returns_cached_value():
    metrics = _probe()
    metrics.cached("hits", lambda: 42)
    assert metrics.cached("hits", lambda: 99) == 42


def test_builder_runs_once():
    metrics = _probe()
    calls = []

    def build():
        calls.append(1)
        return "value"

    metrics.cached("key", build)
    metrics.cached("key", build)
    assert calls == [1]


def test_store_access_never_happens_without_the_lock():
    metrics = _probe()
    metrics.cached("key", lambda: 1)
