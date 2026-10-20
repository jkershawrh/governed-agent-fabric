## Proposed change

Adds `apply_discount` to `carts.py` with half-up discount rounding and
range clamping.

### Proposed replacement for carts.py

```python
"""Cart totals for the storefront."""


def subtotal(items):
    """Sum line totals in cents."""
    return sum(item["cents"] * item["qty"] for item in items)


def apply_discount(total_cents, percent):
    """Discounted total in whole cents, rounding the discount half up.

    `percent` is clamped to the 0-100 range before the discount is
    computed.
    """
    percent = max(0, min(100, percent))
    discount = (total_cents * percent + 50) // 100
    return total_cents - discount
```

### Notes

- The discount is computed as `(total_cents * percent + 50) // 100`,
  which rounds half up without floats.
- `percent` is clamped to 0-100 before the discount is computed.
- The frozen suite passes locally.
