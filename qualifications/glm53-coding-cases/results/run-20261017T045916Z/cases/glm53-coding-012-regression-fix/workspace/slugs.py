"""URL slug generation for the content pipeline."""
def slugify(title):
    """Return the slug for title: lowercase, non-alphanumerics become hyphens.

    The result never starts or ends with a hyphen, and never contains a run
    of more than one hyphen.
    """
    parts = []
    for c in title:
        if c.isalnum():
            parts.append(c.lower())
        elif parts and parts[-1] != "-":
            # Emit a separator only when there is content before it and the
            # previous emitted character is not already a hyphen; this
            # suppresses leading and repeated hyphens in one pass.
            parts.append("-")
    if parts and parts[-1] == "-":
        parts.pop()
    return "".join(parts)
