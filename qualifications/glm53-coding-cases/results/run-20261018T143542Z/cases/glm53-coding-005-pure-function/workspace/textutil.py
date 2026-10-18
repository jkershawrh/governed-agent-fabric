"""Text helpers used by the reporting pipeline."""


def truncate(text, width):
    """Return text cut to width characters, ending with an ellipsis when cut."""
    if len(text) <= width:
        return text
    if width <= 0:
        return ""
    return text[: width - 1] + "…"


def wrap(text, width):
    """Break text into lines of at most width characters without splitting words.

    Words are packed greedily onto the current line for as long as they fit.
    A word that is by itself longer than width is placed on a line of its own
    rather than being split, so joining the returned lines with single spaces
    always reproduces the original word sequence.

    Raises ValueError when width is less than 1.
    """
    if width < 1:
        raise ValueError("width must be at least 1")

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
