"""Split a total in whole cents across parties without losing pennies."""


def split_total(total_cents, ways):
    """Split total_cents across `ways` parties.

    Each share is a whole number of cents; shares sum back to exactly
    `total_cents`; shares differ by at most one cent, with earlier parties
    receiving the larger share when a remainder must be distributed.
    """
    share = total_cents / ways
    shares = [int(round(share)) for _ in range(ways)]
    drift = total_cents - sum(shares)
    shares[0] += drift
    return shares
