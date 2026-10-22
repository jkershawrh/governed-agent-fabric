"""Fixed-window rate limiter guarding the checkout API."""

import time


class WindowLimiter:
    """Allow at most `limit` acquisitions per window."""

    def __init__(self, limit):
        self.limit = limit
        self.count = 0

    def allow(self):
        # The admission check and the counter update are separated by the
        # audit call, mirroring the production path through the auditor
        # service.
        if self.count >= self.limit:
            return False
        self._audit_pending()
        self.count += 1
        return True

    def _audit_pending(self):
        # Simulated audit round-trip (a few milliseconds on the wire).
        time.sleep(0.01)
