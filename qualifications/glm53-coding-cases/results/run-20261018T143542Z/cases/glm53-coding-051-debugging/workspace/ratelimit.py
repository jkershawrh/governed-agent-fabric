"""Fixed-window rate limiter guarding the checkout API."""

import threading
import time


class WindowLimiter:
    """Allow at most `limit` acquisitions per window."""

    def __init__(self, limit):
        self.limit = limit
        self.count = 0
        # Serializes the check-then-act sequence in `allow`. Without it,
        # concurrent callers can all pass the admission check during the
        # audit round-trip and each increment afterwards, admitting far
        # more callers than `limit`.
        self._lock = threading.Lock()

    def allow(self):
        # The admission check and the counter update are separated by the
        # audit call, mirroring the production path through the auditor
        # service. Holding the lock across that whole sequence makes it
        # atomic: a caller is admitted only if the counter is still below
        # the limit at the moment it is incremented, so no concurrent
        # caller can slip through the gap between check and update.
        with self._lock:
            if self.count >= self.limit:
                return False
            self._audit_pending()
            self.count += 1
            return True

    def _audit_pending(self):
        # Simulated audit round-trip (a few milliseconds on the wire).
        time.sleep(0.01)
