"""Split a total in whole cents across parties without losing pennies."""


def split_total(total_cents, ways):
    """Split total_cents across `ways` parties.

    Each share is a whole number of cents; shares sum back to exactly
    `total_cents`; shares differ by at most one cent, with earlier parties
    receiving the larger share when a remainder must be distributed.

    Raises ValueError if `ways` is less than 1.
    """
    if ways < 1:
        raise ValueError(
            "ways must be at least 1, got {!r}".format(ways)
        )
    base, remainder = divmod(total_cents, ways)
    return [base + 1 if i < remainder else base for i in range(ways)]
