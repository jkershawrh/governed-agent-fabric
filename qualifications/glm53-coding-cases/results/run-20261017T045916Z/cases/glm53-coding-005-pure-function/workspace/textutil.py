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

    Words are never split: as many words as fit within ``width``
    characters (separated by single spaces) are placed on each line
    before starting a new one, so joining the returned lines with single
    spaces reproduces the original word sequence.  A word longer than
    ``width`` is placed alone on its own line rather than being split.

    Raises ValueError if width is less than 1.
    """
    if width < 1:
        raise ValueError("width must be at least 1")
    words = text.split()
    if not words:
        return []
    lines = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= width:
            current = current + " " + word
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines
