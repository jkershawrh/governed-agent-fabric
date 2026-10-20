"""Invoice rendering for the billing service."""


def billing_address(invoice):
    """One-line billing address."""
    parts = [
        invoice.get("billing_line1", ""),
        invoice.get("billing_line2", ""),
        invoice.get("billing_city", ""),
    ]
    return ", ".join(p.strip() for p in parts if p.strip())


def shipping_address(invoice):
    """One-line shipping address."""
    parts = [
        invoice.get("shipping_line1", ""),
        invoice.get("shipping_line2", ""),
        invoice.get("shipping_city", ""),
    ]
    return ", ".join(p.strip() for p in parts if p.strip())
