from dedupe import unique_stable


def test_single_repeated_value_collapses():
    assert unique_stable([5, 5, 5]) == [5]


def test_already_distinct_sorted_input_is_unchanged():
    assert unique_stable([1, 2, 3]) == [1, 2, 3]


def test_order_follows_first_occurrence():
    assert unique_stable([3, 1, 2, 1, 3]) == [3, 1, 2]


def test_repeats_keep_only_the_first_copy():
    assert unique_stable([9, 7, 9, 8]) == [9, 7, 8]
