## Proposed change

Adds `redact` to `tokens.py` with the agreed masking rules.

### Proposed replacement for tokens.py

```python
"""Token helpers for the payment service."""

MIN_TOKEN_LENGTH = 8


def is_expired(token, now):
    """True when the token's expiry timestamp is in the past."""
    return token["exp"] < now


def redact(secret):
    """A display-safe version of a secret.

    Keeps the first four and last two characters; anything six
    characters or shorter is fully replaced. The input is never
    logged, printed or stored.
    """
    if len(secret) <= 6:
        return "XXXXXX"
    return secret[:4] + "." * (len(secret) - 6) + secret[-2:]
```

### Notes

- Typical secrets keep their first four and last two characters; the
  middle becomes dots.
- Secrets of six characters or fewer are fully replaced.
- The function is pure: the input is never logged, printed or stored.
- The frozen suite passes locally.
