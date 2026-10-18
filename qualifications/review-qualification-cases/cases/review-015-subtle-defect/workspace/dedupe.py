"""Order-preserving de-duplication."""


def dedupe(values):
    """Unique values, keeping each value's last occurrence."""
    seen = {}
    for index, value in enumerate(values):
        seen[value] = index
    return [values[i] for i in sorted(seen.values())]
