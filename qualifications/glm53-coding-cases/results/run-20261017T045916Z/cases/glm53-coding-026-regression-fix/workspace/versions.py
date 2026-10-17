"""Version comparison for the release views."""
def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1."""
    a_parts = [int(part) for part in a.split(".")]
    b_parts = [int(part) for part in b.split(".")]

    for a_part, b_part in zip(a_parts, b_parts):
        if a_part != b_part:
            return -1 if a_part < b_part else 1

    # All shared components are equal; the longer version (strict
    # extension of the shorter one) compares as greater.
    return (len(a_parts) > len(b_parts)) - (len(a_parts) < len(b_parts))
