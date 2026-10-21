"""Builds the incident summary document for the review tooling."""

SCHEMA_VERSION = "summary/v1"


def _is_blank(fact):
    """Return True when a fact is not a string or is whitespace-only."""
    return not isinstance(fact, str) or not fact.strip()


def build_summary(subject, facts):
    """Return the summary document for an incident review.

    Blank facts (empty strings, whitespace-only strings, or non-string
    values) are dropped so the emitted document satisfies ``schema.json``,
    which requires every fact to be a non-empty string.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "facts": [fact for fact in facts if not _is_blank(fact)],
    }
