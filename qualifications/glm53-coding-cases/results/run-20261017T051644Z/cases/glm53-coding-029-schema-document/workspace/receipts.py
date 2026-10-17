"""Builds the payment receipt document for the ledger tooling."""

SCHEMA_VERSION = "receipt/v1"


def build_receipt(total_cents, currency):
    """Return the receipt document for a completed charge."""
    return {
        "schema_version": SCHEMA_VERSION,
        "total_cents": total_cents,
        "currency": currency.upper(),
    }
