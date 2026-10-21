"""Cart totals for the checkout service."""

from pricing import Price


class Cart:
    def __init__(self):
        self._items = []  # (Price, quantity)

    def add(self, price, quantity=1):
        if not isinstance(price, Price):
            raise TypeError("price must be a Price")
        self._items.append((price, quantity))
        return len(self._items)

    def item_count(self):
        return sum(q for _, q in self._items)

    def total_cents(self):
        return sum(p.cents * q for p, q in self._items)

    def describe(self):
        return f"{self.total_cents()} cents"
