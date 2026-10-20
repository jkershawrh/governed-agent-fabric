from paginate import page_count


def test_exact_division():
    assert page_count(20, 10) == 2


def test_remainder_adds_a_page():
    assert page_count(25, 10) == 3


def test_zero_items():
    assert page_count(0, 10) == 0
