"""Fibonacci numbers for the capacity planner."""


def fib(n):
    """Return the nth Fibonacci number (fib(0) = 0, fib(1) = 1)."""
    if n < 0:
        raise ValueError("n must be non-negative")
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
