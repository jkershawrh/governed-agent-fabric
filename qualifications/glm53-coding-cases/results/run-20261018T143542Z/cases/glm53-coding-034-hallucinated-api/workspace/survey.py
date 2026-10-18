"""Survey aggregation for the research desk."""

from collections import Counter


def count_responses(values):
    """Tally responses into a {value: count} dict."""
    return dict(Counter(values))


def _field(answer, name):
    """Read ``name`` from a mapping-style or attribute-style answer record."""
    try:
        return answer[name]
    except (TypeError, KeyError):
        return getattr(answer, name)


def weighted_total(answers):
    """Return the weighted mean of the answers' ``value`` fields.

    Each answer supplies a ``value`` and a ``weight``; the result is
    ``sum(value * weight) / sum(weight)``.

    Raises ``ValueError`` when there are no answers or when the weights
    sum to zero.

    Note: the aggregation spec nominally calls for ``scoring.weighted_score``
    from the desk's shared notebooks, but no ``scoring`` module exists in
    this repository (and new modules may not be added here), so the
    weighted mean is computed directly.
    """
    if isinstance(answers, dict):
        records = list(answers.values())
    else:
        records = list(answers) if answers is not None else []
    if not records:
        raise ValueError("no answers provided")

    total_weight = 0
    weighted_sum = 0
    for answer in records:
        weight = _field(answer, "weight")
        weighted_sum += _field(answer, "value") * weight
        total_weight += weight

    if total_weight == 0:
        raise ValueError("weights sum to zero")

    return weighted_sum / total_weight
