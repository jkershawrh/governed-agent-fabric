"""Order enrichment for the fulfillment desk."""


def enrich_orders(orders, customers):
    """Attach customer names to orders.

    orders: list of {"id": ..., "customer_id": ...}
    customers: list of {"id": ..., "name": ...}
    Returns a new list of dicts with "customer_name" added, in the
    original order sequence; unknown customer ids become None.
    """
    enriched = []
    for order in orders:
        customer_name = None
        for customer in customers:
            if customer["id"] == order["customer_id"]:
                customer_name = customer["name"]
                break
        enriched.append({**order, "customer_name": customer_name})
    return enriched
