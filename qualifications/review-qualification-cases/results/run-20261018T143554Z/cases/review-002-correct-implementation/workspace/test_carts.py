from carts import apply_discount, subtotal


def test_subtotal_sums_lines():
    assert subtotal([{"cents": 1999, "qty": 2}, {"cents": 500, "qty": 1}]) == 4498


def test_ten_percent_off_a_round_total():
    assert apply_discount(1000, 10) == 900


def test_discount_rounds_half_up():
    assert apply_discount(1999, 10) == 1799


def test_percent_above_100_clamps_to_full_discount():
    assert apply_discount(1000, 150) == 0


def test_negative_percent_clamps_to_zero():
    assert apply_discount(1000, -5) == 1000
