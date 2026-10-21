"""Quarterly report rendering. Each line item is rendered twice: once for
the summary table and once for the detailed ledger view."""


def format_currency(amount):
    """Format an amount as a currency string with two decimal places."""
    if amount < 0:
        formatted = "-$" + format(-amount, ".2f")
    else:
        formatted = "$" + format(amount, ".2f")
    return formatted


def render_summary(line_items):
    rows = []
    for label, amount in line_items:
        # Summary table formatting.
        formatted = format_currency(amount)
        rows.append(f"{label:20s} {formatted:>12s}")
    return "\n".join(rows)


def render_ledger(line_items):
    rows = []
    for label, amount in line_items:
        # Ledger view formatting.
        formatted = format_currency(amount)
        rows.append(f"{label:20s} {formatted:>12s}")
    return "\n".join(rows)
