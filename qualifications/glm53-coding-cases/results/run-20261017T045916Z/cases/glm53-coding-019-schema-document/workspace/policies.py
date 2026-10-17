"""Builds the access policy statement for the guardrail tooling."""
SCHEMA_VERSION = "policy/v1"
def build_policy(subject, enforcement=DEFAULT_ENFORCEMENT):
    """Return the policy statement for the given subject.

    The document includes the required ``enforcement`` field, which the
    schema restricts to the values enumerated in ``ENFORCEMENT_ACTIONS``.
    """
    if enforcement not in ENFORCEMENT_ACTIONS:
        raise ValueError(
            f"enforcement must be one of {ENFORCEMENT_ACTIONS}, got {enforcement!r}"
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "enforcement": enforcement,
    }


ENFORCEMENT_ACTIONS = ("block", "warn")


DEFAULT_ENFORCEMENT = "block"
