"""Money type for the checkout service (amounts in whole cents)."""


class Price:
    def __init__(self, cents):
        if not isinstance(cents, int):
            raise TypeError("cents must be int")
        self.cents = cents

    def __eq__(self, other):
        return isinstance(other, Price) and self.cents == other.cents

    def __repr__(self):
        return f"Price({self.cents})"
