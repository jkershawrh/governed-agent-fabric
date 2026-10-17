"""URL slug generation for the content pipeline."""


def slugify(title):
    """Return the slug for title: lowercase, non-alphanumerics become hyphens.

    The result never starts or ends with a hyphen, and never contains a run
    of more than one hyphen.
    """
    pieces = []
    for c in title:
        if c.isalnum():
            pieces.append(c.lower())
        elif pieces and pieces[-1] != "-":
            # Only emit a hyphen when there is already content and the
            # previous character is not itself a hyphen; this collapses
            # runs of punctuation/spaces into a single separator and
            # prevents a leading hyphen.
            pieces.append("-")
    if pieces and pieces[-1] == "-":
        # Drop a trailing separator left by trailing punctuation/spaces.
        pieces.pop()
    return "".join(pieces)
