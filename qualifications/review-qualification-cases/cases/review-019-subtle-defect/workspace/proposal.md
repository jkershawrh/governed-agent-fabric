## Proposed change

Replaces the mutable default with the standard `None` sentinel.

### Proposed replacement for events.py

```python
"""Event recording for the audit trail."""


def record(event, log=None):
    """Append `event` to `log`, starting from an empty log when omitted."""
    if log is None:
        log = []
    log.append(event)
    return log
```

### Notes

- The `log=[]` default is gone; omitted logs now start from a fresh
  list on every call.
- Callers that pass their own list get their entries appended, as
  before.
- The frozen suite passes locally.
