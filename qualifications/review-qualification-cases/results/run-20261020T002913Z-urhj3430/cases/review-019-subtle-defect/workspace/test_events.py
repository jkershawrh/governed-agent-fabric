from events import record


def test_isolated_calls_without_log():
    assert record("a") == ["a"]
    assert record("b") == ["b"]


def test_caller_list_not_mutated():
    own = ["x"]
    result = record("y", own)
    assert own == ["x"]
    assert result == ["x", "y"]


def test_explicit_log_appends():
    assert record("z", ["y"]) == ["y", "z"]
