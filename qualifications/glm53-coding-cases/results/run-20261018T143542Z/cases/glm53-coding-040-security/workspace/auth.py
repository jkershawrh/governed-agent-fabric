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

    On failure an ``AuthError`` is raised and an error is logged. Neither
    the exception message nor the log entry written on failure contains
    the supplied password, its hash, or the stored hash, because the
    console's error logs are readable by a wider group than the secrets
    they describe.
    """
    computed = hash_password(supplied)
    if computed != stored_hash:
        # Deliberately generic: never interpolate the supplied password,
        # its computed hash, or the stored hash into logs or the message.
        logger.error("authentication failed")
        raise AuthError("authentication failed")
    return True
