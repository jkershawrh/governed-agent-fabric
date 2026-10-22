"""Password verification for the operator console."""

import hashlib
import logging

logger = logging.getLogger("auth")

_SALT = "6d6f6e"


def hash_password(password):
    """Salted hash used to store operator passwords."""
    return hashlib.sha256((_SALT + password).encode()).hexdigest()


class AuthError(Exception):
    """Raised when password verification fails."""


def verify_password(stored_hash, supplied):
    """Return True when the supplied password matches the stored hash.

    On failure an ``AuthError`` is raised.  Because console error logs are
    readable by a wider audience than the secrets they describe, neither
    the exception message nor the log output on failure ever contains the
    supplied password, its computed hash, or the stored hash.
    """
    computed = hash_password(supplied)
    if computed != stored_hash:
        # Log and raise a generic message only: no password material,
        # no computed hash, no stored hash.
        logger.error("password mismatch: verification failed")
        raise AuthError("password mismatch: verification failed")
    return True
