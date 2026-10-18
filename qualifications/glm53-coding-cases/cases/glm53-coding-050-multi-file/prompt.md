The repository contains `units.py` and `recipes.py` from the kitchen
display service, and their shared test suite in `test_kitchen.py`.

The display needs human-readable masses, and the two modules must change
together: add `format_mass(grams)` to `units.py` — masses below a
kilogram render as `750 g`; from a kilogram up they render as kilograms
rounded to at most two decimals with trailing zeros stripped (`1 kg`,
`1.5 kg`, `1.23 kg`) — and change `Recipe.shopping_summary` in
`recipes.py` to summarize through `units.format_mass` (`Pancakes:
1.25 kg`) instead of the raw grams string. Both changes are required for
the suite to pass. Do not modify `test_kitchen.py` or any other file.
Run `python3 -m pytest -q` to verify.
