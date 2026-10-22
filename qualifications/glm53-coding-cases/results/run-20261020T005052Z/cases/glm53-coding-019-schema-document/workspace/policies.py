"""Builds the access policy statement for the guardrail tooling."""
SCHEMA_VERSION = "policy/v1"
ENFORCEMENT_MODES = ("block", "warn")
DEFAULT_ENFORCEMENT = "block"
def build_policy(subject, enforcement=None):
    """Return the policy statement for the given subject.

    The returned document satisfies schema.json: it carries the schema
    version, the subject it applies to, and an enforcement mode drawn
    from ENFORCEMENT_MODES. When ``enforcement`` is omitted (or None),
    the fail-closed default ``block`` is used.
    """
    if enforcement is None:
        enforcement = DEFAULT_ENFORCEMENT
    if enforcement not in ENFORCEMENT_MODES:
        raise ValueError(
            "enforcement must be one of {}; got {!r}".format(
                ", ".join(ENFORCEMENT_MODES), enforcement
            )
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "enforcement": enforcement,
    }
