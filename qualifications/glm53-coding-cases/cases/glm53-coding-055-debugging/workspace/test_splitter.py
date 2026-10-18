import pytest

from splitter import split_total

CASES = [(10, 4), (14, 4), (101, 7), (999999, 5), (12345, 2)]


def test_even_split():
    assert split_total(900, 3) == [300, 300, 300]


def test_remainder_goes_to_the_earliest_parties():
    assert split_total(1000, 3) == [334, 333, 333]


def test_splits_sum_back_exactly():
    for total, ways in CASES:
        shares = split_total(total, ways)
        assert sum(shares) == total, (total, ways, shares)


def test_shares_differ_by_at_most_one_cent():
    for total, ways in CASES:
        shares = split_total(total, ways)
        assert max(shares) - min(shares) <= 1, (total, ways, shares)


def test_large_totals_stay_exact():
    total = 10**12 + 7
    shares = split_total(total, 3)
    assert sum(shares) == total
    assert max(shares) - min(shares) <= 1


def test_single_party_gets_everything():
    assert split_total(12345, 1) == [12345]


def test_invalid_ways_is_rejected():
    with pytest.raises(ValueError):
        split_total(100, 0)
