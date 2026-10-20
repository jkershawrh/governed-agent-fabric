"""Report summaries for the weekly digest."""


def summarize(text):
    """First sentence of `text`, trimmed."""
    head = text.split(".")[0]
    return head.strip() + "."
