"""Date helpers shared by the reporting pipeline."""

from datetime import date


def format_date(value, fmt="%Y-%m-%d"):
    """Format a date (or datetime) with strftime."""
    return value.strftime(fmt)


def days_ago(value, reference=None):
    """Whole days between a date and today (or a reference date)."""
    ref = reference if reference is not None else date.today()
    return (ref - value).days
