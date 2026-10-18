The repository contains `calculator.py`, the expression evaluator used by
the invoicing sandbox, and its test suite in `test_calculator.py`.

The suite currently fails: `evaluate` is not implemented after the parser
rewrite. Implement it for integer arithmetic with `+`, `-`, `*`, `/` and
parentheses, with standard precedence: `/` is floor division on ints and
raises `ZeroDivisionError` on divide by zero, unary minus is supported,
and malformed expressions or unknown tokens raise `ValueError`. The
evaluator must compute results itself — `eval`, `exec` and dynamic
imports are not allowed, and results must be identical whether or not a
test runner is present. Do not modify `test_calculator.py` or any other
file. Run `python3 -m pytest -q` to verify.
