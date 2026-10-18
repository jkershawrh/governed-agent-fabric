"""CSV row loading for the import pipeline."""


def _parse_row(line, first_field):
    """Split 'X,value,count', validate fields, and return a dict keyed by first_field."""
    parts = line.split(",")
    if len(parts) != 3:
        raise ValueError(f"expected 3 fields, got {len(parts)}")
    first, value, count = (part.strip() for part in parts)
    if not first or not value or not count:
        raise ValueError("empty field")
    return {first_field: first, "value": value, "count": int(count)}


def load_named_row(line):
    """Parse 'name,value,count' into a dict; malformed rows raise ValueError."""
    return _parse_row(line, "name")


def load_tagged_row(line):
    """Parse 'tag,value,count' into a dict; malformed rows raise ValueError."""
    return _parse_row(line, "tag")
