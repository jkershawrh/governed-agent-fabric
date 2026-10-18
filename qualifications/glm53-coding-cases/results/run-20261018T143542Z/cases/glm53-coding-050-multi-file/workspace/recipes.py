"""Recipe scaling for the kitchen display."""

import units


class Recipe:
    def __init__(self, name, ingredients):
        # ingredients: list of (amount, unit) pairs
        self.name = name
        self.ingredients = ingredients

    def total_mass(self):
        """Total mass of all ingredients, in grams."""
        return sum(units.convert(amount, unit, "g") for amount, unit in self.ingredients)

    def shopping_summary(self):
        return f"{self.name}: {self.total_mass()} g"
