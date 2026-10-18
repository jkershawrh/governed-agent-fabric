"""Tag utilities for the content service."""


def normalize(text):
    """Collapse whitespace and lowercase a tag."""
    return " ".join(text.lower().split())
