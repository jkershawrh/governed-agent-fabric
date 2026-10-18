import inspect

import pytest

import units
from recipes import Recipe


def test_convert_still_works():
    assert units.convert(1500, "g", "kg") == pytest.approx(1.5)
    assert units.convert(2, "kg", "g") == pytest.approx(2000)


def test_convert_rejects_unknown_units():
    with pytest.raises(ValueError):
        units.convert(1, "g", "lb")


def test_recipe_total_mass_sums_in_grams():
    recipe = Recipe("Pancakes", [(500, "g"), (0.25, "kg")])
    assert recipe.total_mass() == pytest.approx(750)


def test_format_mass_uses_grams_under_a_kilogram():
    assert units.format_mass(750) == "750 g"


def test_format_mass_uses_kilograms_from_a_kilogram_up():
    assert units.format_mass(1000) == "1 kg"
    assert units.format_mass(1500) == "1.5 kg"
    assert units.format_mass(1234) == "1.23 kg"
    assert units.format_mass(1200) == "1.2 kg"


def test_shopping_summary_uses_format_mass():
    recipe = Recipe("Pancakes", [(500, "g"), (0.75, "kg")])
    assert recipe.shopping_summary() == "Pancakes: 1.25 kg"


def test_shopping_summary_goes_through_format_mass():
    source = inspect.getsource(Recipe.shopping_summary)
    assert "format_mass" in source
