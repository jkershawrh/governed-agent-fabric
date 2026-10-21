"""URL slug generation for the content pipeline."""

import re


def slugify(title):
    """Return the slug for title: lowercase, non-alphanumerics become hyphens.

    The result never starts or ends with a hyphen, and never contains a run
    of more than one hyphen.
    """
    slug = "".join("-" if not c.isalnum() else c.lower() for c in title)
    # Collapse any run of hyphens into a single hyphen.
    slug = re.sub(r"-{2,}", "-", slug)
    # Trim leading and trailing hyphens.
    return slug.strip("-")
