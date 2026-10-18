"""Builds the service runbook document used by the on-call tooling."""

SCHEMA_VERSION = "runbook/v1"


def build_runbook(title, owner, steps):
    """Return the runbook document for the given service."""
    return {
        "schema_version": SCHEMA_VERSION,
        "title": title,
        "owner": owner,
        "steps": list(steps),
    }
