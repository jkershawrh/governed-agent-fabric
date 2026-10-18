"""Builds the incident summary document for the review tooling."""

SCHEMA_VERSION = "summary/v1"


def _is_usable_fact(fact):
    """Return True when ``fact`` can be emitted under ``schema.json``.

    The schema requires every fact to be a string of at least one
    character, so blank entries (empty or whitespace-only strings) and
    non-string values are not usable.
    """
    return isinstance(fact, str) and bool(fact.strip())


def build_summary(subject, facts):
    """Return the summary document for an incident review.

    Facts that are blank (empty or whitespace-only strings) or not
    strings at all are dropped, so every emitted fact is a non-empty
    string as required by ``schema.json``. Kept facts are preserved
    verbatim.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "facts": [fact for fact in facts if _is_usable_fact(fact)],
    }
