from versions import compare_versions


def test_same_version_compares_equal():
    assert compare_versions("1.2.3", "1.2.3") == 0


def test_higher_minor_version_wins():
    assert compare_versions("1.2.0", "1.1.9") == 1


def test_double_digit_components_compare_numerically():
    # "10" is greater than "9" numerically, not lexicographically.
    assert compare_versions("1.10.0", "1.9.0") == 1


def test_shorter_version_is_lesser_when_prefix_matches():
    assert compare_versions("1.9", "1.9.1") == -1
