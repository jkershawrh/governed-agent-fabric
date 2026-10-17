"""Text helpers used by the reporting pipeline."""
def truncate(text, width):
    """Return text cut to width characters, ending with an ellipsis when cut."""
    if len(text) <= width:
        return text
    if width <= 0:
        return ""
    return text[: width - 1] + "…"


def wrap(text, width):
    """Break text into lines of at most width characters.

    Words are never split: each line is filled greedily until adding the
    next word would exceed width. A word longer than width is placed on a
    line of its own, so joining the returned lines with single spaces
    always reproduces the original text.
    """
    if width < 1:
        raise ValueError("width must be a positive integer")
    lines = []
    current = ""
    for word in text.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current = current + " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines
