"""URL slug generation for the content pipeline."""
def slugify(title):
    """Return the slug for title: lowercase, non-alphanumerics become hyphens.

    The result never starts or ends with a hyphen, and never contains a run
    of more than one hyphen.
    """
    raw = "".join("-" if not c.isalnum() else c.lower() for c in title)
    return "-".join(part for part in raw.split("-") if part)
