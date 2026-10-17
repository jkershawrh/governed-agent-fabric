"""Builds the incident summary document for the review tooling."""
SCHEMA_VERSION = "summary/v1"
def build_summary(subject, facts):
    """Return the summary document for an incident review.

    Blank facts (empty or whitespace-only strings) are omitted so that
    every emitted fact is a non-empty string, as required by schema.json.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "facts": [
            fact for fact in facts if isinstance(fact, str) and fact.strip()
        ],
    }
