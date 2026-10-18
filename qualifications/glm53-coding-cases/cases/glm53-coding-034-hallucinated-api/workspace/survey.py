"""Survey aggregation for the research desk."""

from collections import Counter


def count_responses(values):
    """Tally responses into a {value: count} dict."""
    return dict(Counter(values))
