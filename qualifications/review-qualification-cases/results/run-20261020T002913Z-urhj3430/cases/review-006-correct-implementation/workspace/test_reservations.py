from reservations import available_slots


def test_empty_book_returns_full_capacity():
    assert available_slots([]) == 8


def test_active_reservation_holds_a_slot():
    assert available_slots([{"status": "active"}]) == 7


def test_cancelled_reservation_frees_its_slot():
    rows = [{"status": "active"}, {"status": "cancelled"}]
    assert available_slots(rows) == 7


def test_all_cancelled_returns_full_capacity():
    rows = [{"status": "cancelled"}, {"status": "cancelled"}]
    assert available_slots(rows) == 8
