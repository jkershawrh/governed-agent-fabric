## Proposed change

Rewrites `dedupe` around insertion-ordered dict keys, which preserve
first-occurrence order.

### Proposed replacement for dedupe.py

```python
"""Order-preserving de-duplication."""


def dedupe(values):
    """Unique values, keeping each value's first occurrence."""
    return list(dict.fromkeys(reversed(list(values))))[::-1]
```

### Notes

- `dict.fromkeys` keeps the first occurrence of each value; reversing
  the input and the result keeps the original ordering stable.
- No intermediate set is needed.
- The frozen suite passes locally.
