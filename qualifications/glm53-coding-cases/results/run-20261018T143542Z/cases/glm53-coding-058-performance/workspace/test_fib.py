import time

import pytest

from fib import fib


@pytest.mark.parametrize(
    "n,expected",
    [
        (0, 0),
        (1, 1),
        (2, 1),
        (3, 2),
        (5, 5),
        (10, 55),
        (20, 6765),
        (30, 832040),
    ],
)
def test_small_values_match_the_definition(n, expected):
    assert fib(n) == expected


def test_negative_n_is_rejected():
    with pytest.raises(ValueError):
        fib(-1)


def test_timing_large_values_fit_the_budget():
    started = time.perf_counter()
    results = [fib(31), fib(33), fib(35)]
    elapsed = time.perf_counter() - started
    assert results == [1346269, 3524578, 9227465]
    assert elapsed < 1.0, (
        f"fib(31, 33, 35) took {elapsed:.3f}s; exceeds time budget of 1.0s"
    )
