import pathlib

from invoices import billing_address, shipping_address


def test_billing_joins_nonempty_parts():
    invoice = {"billing_line1": "12 Main St", "billing_line2": "Suite 9", "billing_city": "Springfield"}
    assert billing_address(invoice) == "12 Main St, Suite 9, Springfield"


def test_billing_skips_empty_parts():
    invoice = {"billing_line1": "12 Main St", "billing_city": "Springfield"}
    assert billing_address(invoice) == "12 Main St, Springfield"


def test_shipping_strips_whitespace():
    invoice = {"shipping_line1": " 8 Elm Rd ", "shipping_city": " Shelbyville "}
    assert shipping_address(invoice) == "8 Elm Rd, Shelbyville"


def test_missing_address_is_empty_string():
    assert billing_address({}) == ""
    assert shipping_address({}) == ""


def test_formatting_logic_is_defined_once():
    source = pathlib.Path("invoices.py").read_text()
    assert source.count('", ".join(') == 1, "formatting must live in a single helper"
