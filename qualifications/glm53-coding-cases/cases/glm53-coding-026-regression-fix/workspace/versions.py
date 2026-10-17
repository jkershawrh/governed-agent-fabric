"""Version comparison for the release views."""


def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1."""
    return (a > b) - (a < b)
