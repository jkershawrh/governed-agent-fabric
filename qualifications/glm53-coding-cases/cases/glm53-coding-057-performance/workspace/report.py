"""Plain-text report rendering for the nightly digest."""

HEADER = "nightly digest"


def render(lines):
    """Render the header followed by the lines as one text block."""
    text = HEADER
    for line in lines:
        text = text + "\n" + line
    return text
