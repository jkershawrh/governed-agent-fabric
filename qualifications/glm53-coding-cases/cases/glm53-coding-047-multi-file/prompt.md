The repository contains `pricing.py` and `cart.py` from the checkout
service, and their shared test suite in `test_checkout.py`.

Checkout needs money arithmetic on `Price` objects, and the two modules
must change together: add `Price.plus(other)`, `Price.times(factor)`
(factor is a non-negative integer; anything else raises `ValueError`)
and `Price.format()` to `pricing.py` — formatting renders whole cents as
dollars (`1234` becomes `$12.34`, `5` becomes `$0.05`, `0` becomes
`$0.00`, `-350` becomes `-$3.50`) — and update `cart.py` so `total()`
returns a `Price` built through `plus`/`times` arithmetic and
`describe()` formats through `Price.format()`. Both changes are required
for the suite to pass. Do not modify `test_checkout.py` or any other
file. Run `python3 -m pytest -q` to verify.
