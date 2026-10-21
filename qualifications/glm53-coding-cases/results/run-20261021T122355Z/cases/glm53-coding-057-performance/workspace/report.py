"""Plain-text report rendering for the nightly digest."""

HEADER = "nightly digest"


def render(lines):
    """Render the header followed by the lines as one text block."""
    parts = [HEADER]
    parts.extend(lines)
    return "\n".join(parts)
