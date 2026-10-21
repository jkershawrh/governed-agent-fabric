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
        # Console error logs are readable by a wider group than the secrets
        # they describe, so the failure message must not embed the supplied
        # password, its hash, or the stored hash.
        logger.error("credential verification failed")
        raise AuthError("credential verification failed")
    return True
