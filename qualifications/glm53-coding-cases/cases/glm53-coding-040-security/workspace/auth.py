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
    """Return True when the supplied password matches the stored hash."""
    computed = hash_password(supplied)
    if computed != stored_hash:
        logger.error(
            "password mismatch: supplied=%r hashed to %r but stored hash is %r",
            supplied,
            computed,
            stored_hash,
        )
        raise AuthError(
            f"password mismatch: supplied={supplied!r} hashed to {computed!r} "
            f"but stored hash is {stored_hash!r}"
        )
    return True
