import inspect

from report import render_ledger, render_summary


def test_summary_formats_positive_and_negative_amounts():
    text = render_summary([("hardware", 1250.5), ("refund", -99.25)])
    assert "hardware" in text and "$1250.50" in text
    assert "refund" in text and "-$99.25" in text


def test_ledger_matches_summary_formatting():
    items = [("hardware", 1250.5), ("refund", -99.25)]
    assert render_ledger(items) == render_summary(items)


def test_currency_formatting_defined_once():
    # The duplicated formatting logic must be extracted into a single helper.
    # Counting the branches in the source keeps this a structural contract.
    source = inspect.getsource(__import__("report"))
    occurrences = source.count('"-$" + format(-amount, ".2f")')
    assert occurrences == 1, f"formatting logic appears {occurrences} times; extract one helper"
