"""Event recording for the audit trail."""


def record(event, log=[]):
    """Append `event` to `log`, starting from an empty log when omitted."""
    log.append(event)
    return log
