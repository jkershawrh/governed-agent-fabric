from windows import windows


def test_four_items_size_two():
    assert windows([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]


def test_uneven_tail_is_covered():
    assert windows([1, 2, 3], 2) == [[1, 2], [2, 3]]


def test_exact_fit_yields_one_window():
    assert windows([1, 2], 2) == [[1, 2]]


def test_size_one_yields_singles():
    assert windows([1, 2, 3], 1) == [[1], [2], [3]]


def test_oversize_yields_none():
    assert windows([1], 2) == []
