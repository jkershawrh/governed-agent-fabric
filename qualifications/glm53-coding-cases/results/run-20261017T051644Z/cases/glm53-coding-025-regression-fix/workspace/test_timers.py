from timers import elapsed_seconds


def test_whole_second_difference():
    assert elapsed_seconds(100.0, 103.0) == 3.0


def test_zero_elapsed():
    assert elapsed_seconds(42.0, 42.0) == 0.0


def test_fractional_seconds_are_preserved():
    assert elapsed_seconds(1.0, 2.5) == 1.5


def test_sub_second_differences_are_not_truncated():
    assert elapsed_seconds(10.25, 10.75) == 0.5
