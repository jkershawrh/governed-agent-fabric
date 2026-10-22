"""Double-entry ledger used by the finance exports."""

import csv
import io
import json


class Ledger:
    def __init__(self):
        self._entries = []

    def add_entry(self, date, account, amount_cents, memo=""):
        self._entries.append(
            {"date": date, "account": account, "amount_cents": amount_cents, "memo": memo}
        )
        return len(self._entries)

    def balance(self, account):
        return sum(e["amount_cents"] for e in self._entries if e["account"] == account)

    def to_json(self):
        return json.dumps(self._entries, sort_keys=True)

    def export_csv(self):
        """Return the ledger as CSV text.

        The header is pinned to ``date,account,amount_cents,memo`` and one
        row is emitted per entry, in insertion order.  Fields are quoted
        only where CSV requires it (embedded delimiter, quote character,
        or newline).
        """
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["date", "account", "amount_cents", "memo"])
        for entry in self._entries:
            writer.writerow(
                [
                    entry["date"],
                    entry["account"],
                    entry["amount_cents"],
                    entry["memo"],
                ]
            )
        return buffer.getvalue()
