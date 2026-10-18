"""Order enrichment for the fulfillment desk."""


def enrich_orders(orders, customers):
    """Attach customer names to orders.

    orders: list of {"id": ..., "customer_id": ...}
    customers: list of {"id": ..., "name": ...}
    Returns a new list of dicts with "customer_name" added, in the
    original order sequence; unknown customer ids become None.
    """
    if not orders:
        return []

    # Index customers by id once: O(len(customers)) work up front instead
    # of rescanning the customer list for every order. The first
    # occurrence of an id wins, matching the previous linear scan's
    # behaviour when customer ids repeat.
    names_by_id = {}
    for customer in customers:
        customer_id = customer["id"]
        if customer_id not in names_by_id:
            names_by_id[customer_id] = customer["name"]

    return [
        {**order, "customer_name": names_by_id.get(order["customer_id"])}
        for order in orders
    ]
