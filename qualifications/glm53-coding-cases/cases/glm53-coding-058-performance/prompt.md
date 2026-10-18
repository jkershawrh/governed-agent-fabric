The repository contains `fib.py`, the Fibonacci helper used by the
capacity planner, and its test suite in `test_fib.py`.

The results are correct but far too slow: the suite's timing test fails
because `fib` recomputes the same subproblems exponentially many times,
and the planner needs values in the thirties.

Make `fib` fast — the timing test requires fib(31), fib(33) and fib(35)
together to finish well inside its budget — while keeping the results
and the `ValueError` for negative input exactly as pinned. Do not modify
`test_fib.py` or any other file. Run `python3 -m pytest -q` to verify.
