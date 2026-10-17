"""Label helpers for the catalog views."""


def singular(label):
    """Return the singular form of a simple plural label."""
    if label.endswith("ies"):
        return label[:-3] + "y"
    if label.endswith("s") and not label.endswith("ss"):
        return label[:-1]
    return label
