"""Version comparison for the release views."""


def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1.

    Each dotted component is compared numerically, so "1.10.0" is
    greater than "1.9.0".  When two versions have identical leading
    components but one has more of them (a strict prefix), the shorter
    version compares as lesser, so "1.9" < "1.9.0".  Equal strings
    compare as equal.
    """
    a_parts = [int(part) for part in a.split(".")]
    b_parts = [int(part) for part in b.split(".")]

    # Compare shared components numerically.
    for a_part, b_part in zip(a_parts, b_parts):
        if a_part != b_part:
            return -1 if a_part < b_part else 1

    # All shared components equal: the version with fewer components
    # (a strict prefix of the other) is lesser.
    if len(a_parts) != len(b_parts):
        return -1 if len(a_parts) < len(b_parts) else 1

    return 0
