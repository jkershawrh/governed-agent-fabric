"""Builds the batch export manifest for the delivery pipeline."""

# Must match the constant pinned by schema.json
# ("schema_version": {"type": "string", "const": "export/v1"}).
SCHEMA_VERSION = "export/v1"


def build_manifest(batch_id, entries):
    """Return the export manifest document for the given batch."""
    return {
        "schema_version": SCHEMA_VERSION,
        "batch_id": batch_id,
        "entries": [{"key": key, "count": count} for key, count in entries],
    }
