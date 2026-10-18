"""Double-entry ledger used by the finance exports."""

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
