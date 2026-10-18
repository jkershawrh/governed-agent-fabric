The repository contains `fulfillment.py`, the order enrichment used by
the fulfillment desk, and its test suite in `test_fulfillment.py`.

The enrichment is correct but too slow: the suite's timing test fails
because `enrich_orders` scans the customer list once per order, and the
desk joins thousands of orders against thousands of customers.

Make the join fast — the timing test requires 16,000 orders joined with
8,000 customers to finish well inside its budget — while keeping the
output exactly as pinned, including order sequence, unknown customers
and unmutated inputs. Do not modify `test_fulfillment.py` or any other
file. Run `python3 -m pytest -q` to verify.
