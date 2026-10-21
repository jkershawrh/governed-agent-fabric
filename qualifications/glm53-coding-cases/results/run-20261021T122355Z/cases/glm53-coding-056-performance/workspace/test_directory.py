import time

from directory import Directory


def build(size):
    directory = Directory()
    for i in range(size):
        directory.add(f"staff-{i:06d}", f"Name {i}")
    return directory


def test_find_returns_the_matching_name():
    directory = build(50)
    assert directory.find("staff-000007") == "Name 7"


def test_find_returns_none_for_unknown_ids():
    directory = build(50)
    assert directory.find("staff-999999") is None


def test_size_counts_entries():
    assert build(100).size() == 100


def test_timing_bulk_lookups_fit_the_budget():
    directory = build(30000)
    needle_ids = [f"staff-{(i * 7919) % 30000:06d}" for i in range(6000)]
    started = time.perf_counter()
    found = [directory.find(entry_id) for entry_id in needle_ids]
    elapsed = time.perf_counter() - started
    assert all(name is not None for name in found)
    assert elapsed < 0.5, (
        f"6000 lookups took {elapsed:.3f}s; exceeds time budget of 0.5s"
    )
