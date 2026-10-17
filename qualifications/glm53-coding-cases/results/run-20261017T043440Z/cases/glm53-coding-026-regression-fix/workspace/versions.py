"""Version comparison for the release views."""
def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1."""
    a_parts = [int(part) for part in a.split(".")]
    b_parts = [int(part) for part in b.split(".")]

    # Compare shared components numerically.
    for a_part, b_part in zip(a_parts, b_parts):
        if a_part != b_part:
            return (a_part > b_part) - (a_part < b_part)

    # All shared components match: a version that is a strict prefix of
    # the other (i.e. has fewer components) compares as lesser.
    return (len(a_parts) > len(b_parts)) - (len(a_parts) < len(b_parts))
