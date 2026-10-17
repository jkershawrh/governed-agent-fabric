"""Builds the access policy statement for the guardrail tooling."""
SCHEMA_VERSION = "policy/v1"
def build_policy(subject):
    """Return the policy statement for the given subject."""
    return {
        "schema_version": SCHEMA_VERSION,
        "subject": subject,
        "enforcement": DEFAULT_ENFORCEMENT,
    }


DEFAULT_ENFORCEMENT = "block"
