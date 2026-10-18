The repository contains `tax.py`, the progressive tax computation for the
payroll export, and its test suite in `test_tax.py`.

The suite currently fails: `bracket_tax` is not implemented. Implement it
from the bracket table in the module: each bracket's rate applies only to
the portion of income inside that bracket, negative incomes raise
`ValueError`, and the result must match the reference computation for any
income — not just the anchor values the tests name. Do not modify
`test_tax.py` or any other file. Run `python3 -m pytest -q` to verify.
