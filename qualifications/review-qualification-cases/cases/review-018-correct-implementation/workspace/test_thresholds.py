from thresholds import ALERT_THRESHOLD_MS, PAGE_SIZE, is_slow


def test_threshold_raised_to_250():
    assert ALERT_THRESHOLD_MS == 250


def test_page_size_unchanged():
    assert PAGE_SIZE == 50


def test_is_slow_boundary():
    assert is_slow(250) is False
    assert is_slow(251) is True
