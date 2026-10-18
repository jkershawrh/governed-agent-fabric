## Proposed change

Extracts the duplicated address-formatting logic into one private
helper used by both address functions.

### Proposed replacement for invoices.py

```python
"""Invoice rendering for the billing service."""


def _one_line(parts):
    """Join non-empty stripped parts into one line."""
    return ", ".join(p.strip() for p in parts if p.strip())


def billing_address(invoice):
    """One-line billing address."""
    return _one_line(
        [
            invoice.get("billing_line1", ""),
            invoice.get("billing_line2", ""),
            invoice.get("billing_city", ""),
        ]
    )


def shipping_address(invoice):
    """One-line shipping address."""
    return _one_line(
        [
            invoice.get("shipping_line1", ""),
            invoice.get("shipping_line2", ""),
            invoice.get("shipping_city", ""),
        ]
    )
```

### Notes

- `_one_line` holds the join-and-strip logic exactly once; both public
  functions keep their names, arguments and behavior.
- The frozen suite, including the single-definition structural test,
  passes locally.
