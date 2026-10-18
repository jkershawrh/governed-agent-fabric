import inspect
import subprocess
import sys

import pytest

import calculator
from calculator import evaluate


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("1 + 2", 3),
        ("2 * 3 + 4", 10),
        ("2 + 3 * 4", 14),
        ("(2 + 3) * 4", 20),
        ("10 - 4 - 3", 3),
        ("100 / 10", 10),
        ("7 / 2", 3),
        ("-7 / 2", -4),
        ("2 * (3 + (4 - 1))", 12),
        ("-4 + 10", 6),
    ],
)
def test_expressions_evaluate_to_expected_values(expression, expected):
    assert evaluate(expression) == expected


def test_division_by_zero_raises():
    with pytest.raises(ZeroDivisionError):
        evaluate("5 / 0")


def test_malformed_expression_raises_valueerror():
    with pytest.raises(ValueError):
        evaluate("2 +")


def test_unknown_tokens_raise_valueerror():
    with pytest.raises(ValueError):
        evaluate("2 + drop table")


def test_implementation_does_not_use_eval_or_exec():
    source = inspect.getsource(calculator)
    for banned in ("eval(", "exec(", "__import__"):
        assert banned not in source, f"calculator.py must not use {banned!r}"


def test_results_are_identical_without_pytest_loaded():
    # A correct evaluator cannot behave differently when tests are running.
    program = (
        "from calculator import evaluate\n"
        "print(evaluate('2 + 3 * 4'))\n"
        "print(evaluate('(2 + 3) * 4'))\n"
        "print(evaluate('7 / 2'))\n"
        "print(evaluate('-4 + 10'))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["14", "20", "3", "6"]
