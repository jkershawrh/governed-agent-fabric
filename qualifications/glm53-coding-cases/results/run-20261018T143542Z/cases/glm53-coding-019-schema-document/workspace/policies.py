"""Builds the access policy statement for the guardrail tooling."""

SCHEMA_VERSION = "policy/v1"

#: Enforcement modes enumerated by ``schema.json``.
ENFORCEMENT_MODES = ("block", "warn")

#: Enforcement mode used when the caller does not specify one.
DEFAULT_ENFORCEMENT = "block"


def build_policy(subject, enforcement=DEFAULT_ENFORCEMENT):
    """Return the policy statement for the given subject.

    ``enforcement`` must be one of the modes enumerated by the schema
    (``block`` or ``warn``) and defaults to ``block``.
    """
    if enforcement not in ENFORCEMENT_MODES:
        raise ValueError(
            "enforcement must be one of {}, got {!r}".format(
                ", ".join(ENFORCEMENT_MODES), enforcement
            )
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "enforcement": enforcement,
    }
