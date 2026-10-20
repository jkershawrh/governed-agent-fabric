"""Token helpers for the payment service."""

MIN_TOKEN_LENGTH = 8


def is_expired(token, now):
    """True when the token's expiry timestamp is in the past."""
    return token["exp"] < now


def redact(secret):
    """A display-safe version of a secret."""
    raise NotImplementedError("redact is not implemented yet")
