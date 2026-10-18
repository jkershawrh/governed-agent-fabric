The repository contains `inventory.py`, the item search over the store
database, and its test suite in `test_inventory.py`.

Search terms come from the storefront and are untrusted. The suite
currently fails because `find_items` interpolates the term into the SQL
text (`f"... LIKE '%{term}%'"`), so quotes in a term change the meaning
of the query — an injection widens the filter to every row, and some
inputs crash the query outright.

Fix `find_items` so the search term is only ever data: pass it to the
query as a bound parameter and keep the pinned behavior — substring
matches, no rows for non-matches, and quotes treated as literal text. Do
not modify `test_inventory.py` or any other file. Run
`python3 -m pytest -q` to verify.
