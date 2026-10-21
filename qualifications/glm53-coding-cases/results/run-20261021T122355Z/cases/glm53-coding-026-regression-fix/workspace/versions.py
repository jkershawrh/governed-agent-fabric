"""Version comparison for the release views."""


def _numeric_components(version):
    """Split a dotted version string into its numeric components."""
    return [int(component) for component in version.split(".")]


def compare_versions(a, b):
    """Compare dotted numeric versions a and b: -1, 0 or 1."""
    a_components = _numeric_components(a)
    b_components = _numeric_components(b)

    # Compare each dotted component numerically.
    for a_value, b_value in zip(a_components, b_components):
        if a_value != b_value:
            return -1 if a_value < b_value else 1

    # All shared components are equal: a strict prefix compares as lesser.
    if len(a_components) < len(b_components):
        return -1
    if len(a_components) > len(b_components):
        return 1
    return 0
