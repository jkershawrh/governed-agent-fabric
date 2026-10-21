"""Order enrichment for the fulfillment desk."""


def enrich_orders(orders, customers):
    """Attach customer names to orders.

    orders: list of {"id": ..., "customer_id": ...}
    customers: list of {"id": ..., "name": ...}
    Returns a new list of dicts with "customer_name" added, in the
    original order sequence; unknown customer ids become None.
    """
    # Index customers by id once so each order lookup is O(1) instead of
    # rescanning the whole customer list per order. This turns the
    # O(orders * customers) nested scan into O(orders + customers).
    # setdefault keeps the first occurrence for duplicate ids, matching
    # the previous linear scan's "first match wins" behavior.
    customers_by_id = {}
    for customer in customers:
        customers_by_id.setdefault(customer["id"], customer)

    enriched = []
    for order in orders:
        customer = customers_by_id.get(order["customer_id"])
        customer_name = customer["name"] if customer is not None else None
        enriched.append({**order, "customer_name": customer_name})
    return enriched
