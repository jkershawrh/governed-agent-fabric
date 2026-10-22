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
        raise ValueError(f"income must be non-negative, got {income!r}")

    tax = 0.0
    lower = 0
    for upper, rate in BRACKETS:
        if income <= upper:
            # Income ends inside this bracket: tax only the portion here.
            tax += (income - lower) * rate
            return tax
        # Income fills this bracket entirely: tax it in full and move up.
        tax += (upper - lower) * rate
        lower = upper
    return tax
