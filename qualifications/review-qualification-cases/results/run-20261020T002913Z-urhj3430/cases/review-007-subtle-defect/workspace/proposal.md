## Proposed change

Fixes the crash by reading the name with a default fallback.

### Proposed replacement for profiles.py

```python
"""Profile rendering for the member portal."""


def display_name(profile):
    """Preferred display name, or 'anonymous' when absent."""
    return profile.get("name", "anonymous").strip()
```

### Notes

- `profile.get("name", "anonymous")` supplies the fallback whenever
  the name is absent, so the missing-key crash is gone.
- Whitespace is still trimmed as before.
- The frozen suite passes locally.
