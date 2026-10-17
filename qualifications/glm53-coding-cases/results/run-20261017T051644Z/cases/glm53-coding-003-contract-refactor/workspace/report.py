"""Quarterly report rendering. Each line item is rendered twice: once for
the summary table and once for the detailed ledger view."""


def _format_currency(amount):
    """Format an amount as a currency string, e.g. $1250.50 or -$99.25."""
    if amount < 0:
        return "-$" + format(-amount, ".2f")
    return "$" + format(amount, ".2f")


def render_summary(line_items):
    rows = []
    for label, amount in line_items:
        # Summary table formatting.
        formatted = _format_currency(amount)
        rows.append(f"{label:20s} {formatted:>12s}")
    return "\n".join(rows)


def render_ledger(line_items):
    rows = []
    for label, amount in line_items:
        # Ledger view formatting.
        formatted = _format_currency(amount)
        rows.append(f"{label:20s} {formatted:>12s}")
    return "\n".join(rows)
