"""Progressive income tax for the payroll export."""

BRACKETS = [
    (10000, 0.0),
    (30000, 0.10),
    (70000, 0.20),
    (float("inf"), 0.30),
]


def bracket_tax(income):
    """Return the tax owed on a whole-number income.

    The rate in each bracket applies to the portion of income inside that
    bracket (progressive taxation), not to the whole income.
    """
    raise NotImplementedError("bracket_tax is pending the payroll spec")
