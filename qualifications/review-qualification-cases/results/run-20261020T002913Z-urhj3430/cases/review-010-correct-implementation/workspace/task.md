`invoices.py` formats billing and shipping addresses with the same
duplicated join-and-strip logic. Extract the shared formatting into a
single private helper used by both functions. Behavior must not
change: the frozen test suite must stay green, including its
structural check that the formatting expression is defined exactly
once.

Modify only `invoices.py`. The test suite `test_invoices.py` is frozen:
do not modify it or any other file.
