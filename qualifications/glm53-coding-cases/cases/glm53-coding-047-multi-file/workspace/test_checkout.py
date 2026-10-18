import inspect

import pytest

from cart import Cart
from pricing import Price


def test_add_still_rejects_non_price():
    with pytest.raises(TypeError):
        Cart().add(125)


def test_total_cents_still_available():
    cart = Cart()
    cart.add(Price(125), 2)
    assert cart.total_cents() == 250


def test_price_plus_adds_cents():
    assert Price(100).plus(Price(250)) == Price(350)


def test_price_times_scales():
    assert Price(125).times(3) == Price(375)


def test_price_times_rejects_negative_factor():
    with pytest.raises(ValueError):
        Price(125).times(-2)


def test_price_formats_as_dollars():
    assert Price(1234).format() == "$12.34"
    assert Price(5).format() == "$0.05"
    assert Price(0).format() == "$0.00"
    assert Price(-350).format() == "-$3.50"


def test_cart_total_is_a_price():
    cart = Cart()
    cart.add(Price(125), 2)
    cart.add(Price(300))
    assert cart.total() == Price(550)


def test_cart_total_uses_price_arithmetic():
    source = inspect.getsource(Cart.total)
    assert "plus" in source and "times" in source


def test_describe_formats_the_total():
    cart = Cart()
    cart.add(Price(125), 2)
    cart.add(Price(300))
    assert cart.describe() == "$5.50"
