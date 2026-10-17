"""Record sorting for the table views."""
def sort_by_name(records):
    """Return the records sorted case-insensitively by their name field."""
    return _sorted_by_field(records, "name")
def sort_by_owner(records):
    """Return the records sorted case-insensitively by their owner field."""
    return _sorted_by_field(records, "owner")


def _sorted_by_field(records, field):
    """Return the records sorted case-insensitively by the given field.

    Shared decorate-sort-undecorate implementation used by the public
    sorters below.
    """
    decorated = [(r[field].strip().lower(), r) for r in records]
    decorated.sort(key=lambda pair: pair[0])
    return [r for _, r in decorated]
