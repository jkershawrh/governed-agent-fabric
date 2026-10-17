"""Builds the capability catalog export document.

The export must validate against schema.json before it can be shipped to
the consumer application."""
import json
from datetime import datetime, timezone
def build_catalog(items=None):
    """Build the catalog export document.

    Returns a mapping that validates against ``schema.json``.  In
    particular, it carries the required ``generated_at`` field: an
    ISO-8601 timestamp in UTC — a string that starts with a date —
    taken from the current time via
    ``datetime.now(timezone.utc).isoformat()``, e.g.
    ``"2025-01-15T10:30:00.123456+00:00"``.
    """
    document = {
        # Required by the schema: when the export was generated.
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": list(items) if items is not None else [],
    }
    return document
