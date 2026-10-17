"""Text helpers used by the reporting pipeline."""
def truncate(text, width):
    """Return text cut to width characters, ending with an ellipsis when cut."""
    if len(text) <= width:
        return text
    if width <= 0:
        return ""
    return text[: width - 1] + "…"


def wrap(text, width):
    """Break ``text`` into lines of at most ``width`` characters.

    Words are never split across lines: each line is filled greedily with
    as many whole words as fit within ``width`` characters (words on a
    line are joined by single spaces).  A word that is by itself longer
    than ``width`` is placed on a line of its own rather than being
    broken, so joining the returned lines with single spaces always
    reproduces the input text.

    Args:
        text: The text to wrap.
        width: The maximum number of characters per line.

    Returns:
        A list of wrapped lines (empty list for blank input).

    Raises:
        ValueError: If ``width`` is less than 1.
    """
    if width < 1:
        raise ValueError("width must be at least 1, got {!r}".format(width))

    words = text.split()
    lines = []
    current = None

    for word in words:
        if current is None:
            # First word on a line: always accept it, even when it alone
            # exceeds ``width`` (words are never split).
            current = word
        elif len(current) + 1 + len(word) <= width:
            current = current + " " + word
        else:
            lines.append(current)
            current = word

    if current is not None:
        lines.append(current)

    return lines
