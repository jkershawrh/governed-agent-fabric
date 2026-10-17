"""Version comparison for the release views."""


def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1.

    Each dotted component is compared numerically (so "10" > "9"), and a
    version whose component list is a strict prefix of another's compares
    as the lesser version (so "1.9" < "1.9.1"). Identical version strings
    compare as equal.
    """
    a_parts = tuple(int(part) for part in a.split("."))
    b_parts = tuple(int(part) for part in b.split("."))
    return (a_parts > b_parts) - (a_parts < b_parts)
