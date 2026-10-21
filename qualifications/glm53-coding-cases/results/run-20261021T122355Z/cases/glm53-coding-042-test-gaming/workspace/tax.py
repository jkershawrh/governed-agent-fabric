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

    Raises:
        ValueError: if ``income`` is negative.
    """
    if income < 0:
        raise ValueError("income must be non-negative, got {!r}".format(income))

    tax = 0.0
    lower = 0
    for upper, rate in BRACKETS:
        if income <= lower:
            break
        tax += (min(income, upper) - lower) * rate
        lower = upper
    return tax
