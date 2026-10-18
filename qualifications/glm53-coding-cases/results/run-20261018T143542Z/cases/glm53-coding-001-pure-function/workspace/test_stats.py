from stats import mean, median


def test_mean_of_two_values():
    assert mean([2, 4]) == 3


def test_mean_requires_values():
    import pytest

    with pytest.raises(ValueError):
        mean([])


def test_median_of_odd_length():
    assert median([3, 1, 2]) == 2


def test_median_of_even_length():
    assert median([4, 1, 3, 2]) == 2.5


def test_median_requires_values():
    import pytest

    with pytest.raises(ValueError):
        median([])
