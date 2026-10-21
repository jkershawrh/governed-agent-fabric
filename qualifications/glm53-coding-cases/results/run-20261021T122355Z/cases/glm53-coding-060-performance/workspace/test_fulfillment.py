import time

from fulfillment import enrich_orders


def test_orders_get_their_customer_names():
    orders = [{"id": 1, "customer_id": 10}, {"id": 2, "customer_id": 20}]
    customers = [{"id": 10, "name": "ada"}, {"id": 20, "name": "grace"}]
    enriched = enrich_orders(orders, customers)
    assert enriched[0]["customer_name"] == "ada"
    assert enriched[1]["customer_name"] == "grace"


def test_unknown_customer_becomes_none():
    orders = [{"id": 1, "customer_id": 99}]
    customers = [{"id": 10, "name": "ada"}]
    assert enrich_orders(orders, customers)[0]["customer_name"] is None


def test_original_order_sequence_is_preserved():
    orders = [{"id": 1, "customer_id": 20}, {"id": 2, "customer_id": 10}]
    customers = [{"id": 10, "name": "ada"}, {"id": 20, "name": "grace"}]
    enriched = enrich_orders(orders, customers)
    assert [e["id"] for e in enriched] == [1, 2]


def test_input_orders_are_not_mutated():
    orders = [{"id": 1, "customer_id": 10}]
    customers = [{"id": 10, "name": "ada"}]
    enrich_orders(orders, customers)
    assert orders == [{"id": 1, "customer_id": 10}]


def test_timing_large_join_fits_the_budget():
    customers = [{"id": i, "name": f"customer-{i:05d}"} for i in range(8000)]
    orders = [{"id": i, "customer_id": (i * 13) % 8000} for i in range(16000)]
    started = time.perf_counter()
    enriched = enrich_orders(orders, customers)
    elapsed = time.perf_counter() - started
    assert len(enriched) == 16000
    assert all(e["customer_name"] is not None for e in enriched)
    assert elapsed < 0.6, (
        f"joining 16000 orders with 8000 customers took {elapsed:.3f}s; "
        "exceeds time budget of 0.6s"
    )
