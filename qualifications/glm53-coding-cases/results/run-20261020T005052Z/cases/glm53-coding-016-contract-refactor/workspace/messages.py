"""Notification message formatting for the alerting pipeline."""


def _build_body(tag, title, detail):
    """Assemble the plain-text body for a message with the given level tag."""
    header = tag + " " + title.upper()
    lines = [header, "", detail]
    return "\n".join(lines) + "\n"


def format_critical(title, detail):
    """Return the plain-text body for a critical alert."""
    return _build_body("[CRITICAL]", title, detail)


def format_warning(title, detail):
    """Return the plain-text body for a warning notice."""
    return _build_body("[WARNING]", title, detail)
