from grouping import first_or_none, index_by


def test_first_or_none_finds_match():
    assert first_or_none([1, 2, 3], lambda n: n % 2 == 0) == 2


def test_first_or_none_returns_none_without_match():
    assert first_or_none([1, 3], lambda n: n % 2 == 0) is None


def test_index_by_maps_key_to_record():
    records = [{"id": "a", "n": 1}, {"id": "b", "n": 2}]
    assert index_by(records, lambda r: r["id"]) == {"a": records[0], "b": records[1]}


def test_index_by_later_records_overwrite_earlier_ones():
    records = [{"id": "a", "n": 1}, {"id": "a", "n": 2}]
    assert index_by(records, lambda r: r["id"]) == {"a": records[1]}


def test_index_by_empty_input():
    assert index_by([], lambda r: r) == {}
