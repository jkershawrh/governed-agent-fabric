from intervals import intersection, overlaps


def test_touching_intervals_overlap():
    assert overlaps(1, 5, 5, 9)


def test_disjoint_intervals_do_not_overlap():
    assert not overlaps(1, 4, 6, 9)


def test_intersection_of_overlapping_intervals():
    assert intersection(1, 5, 3, 8) == (3, 5)


def test_intersection_of_identical_intervals():
    assert intersection(2, 4, 2, 4) == (2, 4)


def test_intersection_of_disjoint_intervals_is_none():
    assert intersection(1, 4, 6, 9) is None
