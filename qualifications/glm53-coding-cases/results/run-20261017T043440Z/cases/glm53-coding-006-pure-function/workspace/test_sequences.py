import pytest

from sequences import std_dev, variance


def test_variance_of_constant_sequence_is_zero():
    assert variance([4, 4, 4]) == 0


def test_variance_of_known_sequence():
    assert variance([1, 2, 3, 4]) == pytest.approx(1.25)


def test_variance_requires_values():
    with pytest.raises(ValueError):
        variance([])


def test_std_dev_is_square_root_of_variance():
    assert std_dev([1, 2, 3, 4]) == pytest.approx(1.25 ** 0.5)


def test_std_dev_of_constant_sequence_is_zero():
    assert std_dev([7, 7]) == 0.0


def test_std_dev_requires_values():
    with pytest.raises(ValueError):
        std_dev([])
