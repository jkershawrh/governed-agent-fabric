"""Record sorting for the table views."""


def sort_by_name(records):
    """Return the records sorted case-insensitively by their name field."""
    decorated = [(r["name"].strip().lower(), r) for r in records]
    decorated.sort(key=lambda pair: pair[0])
    return [r for _, r in decorated]


def sort_by_owner(records):
    """Return the records sorted case-insensitively by their owner field."""
    decorated = [(r["owner"].strip().lower(), r) for r in records]
    decorated.sort(key=lambda pair: pair[0])
    return [r for _, r in decorated]
