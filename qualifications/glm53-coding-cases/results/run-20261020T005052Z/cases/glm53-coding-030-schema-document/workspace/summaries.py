"""Builds the incident summary document for the review tooling."""

SCHEMA_VERSION = "summary/v1"


def _is_usable_fact(fact):
    """Return True when ``fact`` can be emitted in the summary document.

    The schema requires every entry in ``facts`` to be a string with at
    least one character, so non-string values and blank strings (empty or
    whitespace-only) must be dropped.
    """
    return isinstance(fact, str) and bool(fact.strip())


def build_summary(subject, facts):
    """Return the summary document for an incident review."""
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "facts": [fact for fact in facts if _is_usable_fact(fact)],
    }
