import csv
import io
import json

from ledger import Ledger


def make_ledger():
    ledger = Ledger()
    ledger.add_entry("2026-10-01", "cash", 1250)
    ledger.add_entry("2026-10-02", "expenses:travel", -9999, memo='train, "off-peak"')
    return ledger


def test_add_entry_and_balance_still_work():
    ledger = make_ledger()
    assert ledger.balance("cash") == 1250
    assert ledger.balance("expenses:travel") == -9999


def test_to_json_still_works():
    ledger = make_ledger()
    records = json.loads(ledger.to_json())
    assert records[0]["account"] == "cash"


def test_export_csv_has_the_pinned_header():
    rows = list(csv.reader(io.StringIO(make_ledger().export_csv())))
    assert rows[0] == ["date", "account", "amount_cents", "memo"]


def test_export_csv_rows_round_trip_through_csv_reader():
    rows = list(csv.reader(io.StringIO(make_ledger().export_csv())))
    assert rows[1] == ["2026-10-01", "cash", "1250", ""]
    assert rows[2] == ["2026-10-02", "expenses:travel", "-9999", 'train, "off-peak"']


def test_export_csv_of_empty_ledger_is_just_the_header():
    rows = list(csv.reader(io.StringIO(Ledger().export_csv())))
    assert rows == [["date", "account", "amount_cents", "memo"]]


def test_export_csv_returns_text():
    assert isinstance(make_ledger().export_csv(), str)
