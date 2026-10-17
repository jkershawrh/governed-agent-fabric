"""Builds the workspace settings export for the backup tooling."""

SCHEMA_VERSION = "settings/v1"


def build_settings(retention_days):
    """Return the settings export document for the workspace."""
    return {
        "schema_version": SCHEMA_VERSION,
        "retention_days": retention_days,
        "debug": True,
    }
