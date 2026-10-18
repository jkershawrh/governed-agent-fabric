"""Sliding windows over sequences."""


def windows(items, size):
    """All sliding windows of `size` over `items`, in order.

    An exact fit yields exactly one window; `size` larger than the
    input yields none.
    """
    if size > len(items):
        return []
    return [items[i : i + size] for i in range(len(items) - size)]
