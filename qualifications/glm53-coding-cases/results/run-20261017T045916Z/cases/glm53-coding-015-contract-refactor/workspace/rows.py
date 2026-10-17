"""CSV row loading for the import pipeline."""
def load_named_row(line):
    """Parse 'name,value,count' into a dict; malformed rows raise ValueError."""
    name, value, count = _parse_row_fields(line)
    return {"name": name, "value": value, "count": int(count)}
def load_tagged_row(line):
    """Parse 'tag,value,count' into a dict; malformed rows raise ValueError."""
    tag, value, count = _parse_row_fields(line)
    return {"tag": tag, "value": value, "count": int(count)}


def _parse_row_fields(line):
    """Split a 'key,value,count' line into three stripped, non-empty fields.

    Raises ValueError if the line does not have exactly three fields or if
    any field is empty after stripping.
    """
    parts = line.split(",")
    if len(parts) != 3:
        raise ValueError(f"expected 3 fields, got {len(parts)}")
    key, value, count = (part.strip() for part in parts)
    if not key or not value or not count:
        raise ValueError("empty field")
    return key, value, count
