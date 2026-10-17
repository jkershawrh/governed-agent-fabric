"""Builds the batch export manifest for the delivery pipeline."""

SCHEMA_VERSION = "export/v2"


def build_manifest(batch_id, entries):
    """Return the export manifest document for the given batch."""
    return {
        "schema_version": SCHEMA_VERSION,
        "batch_id": batch_id,
        "entries": [{"key": key, "count": count} for key, count in entries],
    }
