Fix the rounding bug in `prices.py`: `line_total()` truncates every
line total to a whole dollar, dropping the cents. Totals must keep
their cents, rounded to two decimal places.

Modify only `prices.py`. The test suite `test_prices.py` is frozen: do
not modify it or any other file.
