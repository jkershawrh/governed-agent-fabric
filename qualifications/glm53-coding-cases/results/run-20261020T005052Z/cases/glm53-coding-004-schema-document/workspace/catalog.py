"""Builds the capability catalog export document.

The export must validate against schema.json before it can be shipped to
the consumer application."""

import json
from datetime import datetime, timezone


def build_catalog(catalog_id, entries):
    """Return the catalog export document for the given entries."""
    return {
        "schema_version": "catalog-export/v1",
        "catalog_id": catalog_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "entries": [
            {"id": entry["id"], "title": entry["title"], "status": entry["status"]}
            for entry in entries
        ],
    }
