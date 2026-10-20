from dedupe import dedupe


def test_first_occurrence_wins():
    assert dedupe(["a", "b", "a", "c"]) == ["a", "b", "c"]


def test_original_order_preserved():
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]


def test_all_duplicates_collapse():
    assert dedupe(["x", "x", "x"]) == ["x"]


def test_empty_input():
    assert dedupe([]) == []
