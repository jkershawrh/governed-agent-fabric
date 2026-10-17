"""Builds the incident summary document for the review tooling."""

SCHEMA_VERSION = "summary/v1"


def build_summary(subject, facts):
    """Return the summary document for an incident review.

    Blank facts (empty or whitespace-only strings) are dropped so the
    document satisfies schema.json, which requires every fact to be a
    non-empty string.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "facts": [
            fact for fact in facts if isinstance(fact, str) and fact.strip()
        ],
    }
