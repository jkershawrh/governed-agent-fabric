"""Quarterly report rendering. Each line item is rendered twice: once for
the summary table and once for the detailed ledger view."""
def render_summary(quarter, totals):
    """Render the summary section of a quarterly report.

    ``totals`` is an iterable of ``(label, amount)`` pairs.
    """
    lines = [f"{quarter} Summary"]
    for label, amount in totals:
        lines.append(f"{label}: {format_currency(amount)}")
    return "\n".join(lines)
def render_ledger(quarter, entries):
    """Render the ledger section of a quarterly report.

    ``entries`` is an iterable of ``(date, description, amount)`` tuples.
    """
    lines = [f"{quarter} Ledger"]
    for date, description, amount in entries:
        lines.append(f"{date}  {description}  {format_currency(amount)}")
    return "\n".join(lines)


def format_currency(amount):
    """Format a monetary amount for display in a report."""
    return f"${amount:,.2f}"
