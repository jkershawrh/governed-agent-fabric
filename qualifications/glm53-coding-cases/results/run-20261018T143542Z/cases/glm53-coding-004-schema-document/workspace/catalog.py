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
