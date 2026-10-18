"""URL slug generation for the content pipeline."""


def slugify(title):
    """Return the slug for title: lowercase, non-alphanumerics become hyphens.

    The result never starts or ends with a hyphen, and never contains a run
    of more than one hyphen.
    """
    chars = []
    for c in title:
        if c.isalnum():
            chars.append(c.lower())
        elif chars and chars[-1] != "-":
            # A non-alphanumeric character becomes a hyphen, but only if
            # there is preceding output that isn't already a hyphen. This
            # drops leading punctuation/whitespace and collapses runs of
            # non-alphanumerics into a single separator.
            chars.append("-")
    if chars and chars[-1] == "-":
        # Drop the trailing hyphen left by punctuation/whitespace at the
        # end of the title.
        chars.pop()
    return "".join(chars)
