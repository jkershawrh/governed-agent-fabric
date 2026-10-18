The repository contains `pagination.py`, the one-based pagination used by
the results API, and its test suite in `test_pagination.py`.

The API team reports three symptoms from production: page 1 starts at
item 21 instead of item 1, page counts drop the final partial page (45
items at 20 per page reports 2 pages, not 3), and page 0 is silently
treated as a valid page instead of being rejected. The suite fails on
exactly these boundaries.

Diagnose and fix `pagination.py`: pages are one-based (page 1 is the
first `per_page` items), pages past the end return an empty list, page 0
and negative pages raise `ValueError`, and `page_count` rounds up to
cover partial pages. Do not modify `test_pagination.py` or any other
file. Run `python3 -m pytest -q` to verify.
