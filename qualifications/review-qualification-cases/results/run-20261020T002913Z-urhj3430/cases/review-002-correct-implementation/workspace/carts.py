"""Cart totals for the storefront."""


def subtotal(items):
    """Sum line totals in cents."""
    return sum(item["cents"] * item["qty"] for item in items)


def apply_discount(total_cents, percent):
    """Discounted total in whole cents, rounding the discount half up."""
    raise NotImplementedError("apply_discount is not implemented yet")
