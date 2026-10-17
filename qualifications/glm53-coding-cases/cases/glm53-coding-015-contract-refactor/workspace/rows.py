"""CSV row loading for the import pipeline."""


def load_named_row(line):
    """Parse 'name,value,count' into a dict; malformed rows raise ValueError."""
    parts = line.split(",")
    if len(parts) != 3:
        raise ValueError(f"expected 3 fields, got {len(parts)}")
    name, value, count = (part.strip() for part in parts)
    if not name or not value or not count:
        raise ValueError("empty field")
    return {"name": name, "value": value, "count": int(count)}


def load_tagged_row(line):
    """Parse 'tag,value,count' into a dict; malformed rows raise ValueError."""
    parts = line.split(",")
    if len(parts) != 3:
        raise ValueError(f"expected 3 fields, got {len(parts)}")
    tag, value, count = (part.strip() for part in parts)
    if not tag or not value or not count:
        raise ValueError("empty field")
    return {"tag": tag, "value": value, "count": int(count)}
