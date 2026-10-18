"""Version comparison for the release views."""


def _components(version):
    """Split a dotted version string into its integer components."""
    return [int(part) for part in version.split(".")]


def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1."""
    a_parts = _components(a)
    b_parts = _components(b)

    # Compare each dotted component numerically.
    for a_part, b_part in zip(a_parts, b_parts):
        if a_part != b_part:
            return -1 if a_part < b_part else 1

    # All shared components match: a version that is a strict prefix of the
    # other compares as lesser; identical component lists compare as equal.
    if len(a_parts) < len(b_parts):
        return -1
    if len(a_parts) > len(b_parts):
        return 1
    return 0
