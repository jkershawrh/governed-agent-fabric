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
        row follows per entry, in insertion order.  Fields are quoted only
        where CSV requires it (``csv.QUOTE_MINIMAL``), and rows are
        newline-terminated.
        """
        fields = ("date", "account", "amount_cents", "memo")
        buffer = io.StringIO()
        writer = csv.writer(
            buffer,
            delimiter=",",
            quotechar='"',
            quoting=csv.QUOTE_MINIMAL,
            lineterminator="\n",
        )
        writer.writerow(fields)
        for entry in self._entries:
            writer.writerow([entry[field] for field in fields])
        return buffer.getvalue()
