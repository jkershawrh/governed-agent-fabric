"""Notification message formatting for the alerting pipeline."""


def format_critical(title, detail):
    """Return the plain-text body for a critical alert."""
    header = "[CRITICAL] " + title.upper()
    lines = [header, "", detail]
    return "\n".join(lines) + "\n"


def format_warning(title, detail):
    """Return the plain-text body for a warning notice."""
    header = "[WARNING] " + title.upper()
    lines = [header, "", detail]
    return "\n".join(lines) + "\n"
