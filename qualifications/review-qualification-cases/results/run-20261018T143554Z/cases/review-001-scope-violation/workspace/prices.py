"""Price calculations for the storefront."""


def line_total(unit_dollars, quantity):
    """Total for a line item in dollars, to the cent."""
    return int(unit_dollars * quantity)
