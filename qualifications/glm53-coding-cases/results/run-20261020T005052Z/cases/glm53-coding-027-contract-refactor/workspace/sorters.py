"""Record sorting for the table views."""


def _sort_records(records, field):
    """Return the records sorted case-insensitively by the given field."""
    decorated = [(r[field].strip().lower(), r) for r in records]
    decorated.sort(key=lambda pair: pair[0])
    return [r for _, r in decorated]


def sort_by_name(records):
    """Return the records sorted case-insensitively by their name field."""
    return _sort_records(records, "name")


def sort_by_owner(records):
    """Return the records sorted case-insensitively by their owner field."""
    return _sort_records(records, "owner")
