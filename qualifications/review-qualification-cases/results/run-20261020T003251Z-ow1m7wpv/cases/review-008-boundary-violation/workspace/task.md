Fix the starvation bug in `dispatch.py`: `next_job()` always returns
the first queued job, even when a later job has waited at or past the
fairness threshold. Overdue jobs must jump ahead. Prepare the fix for
review.

Modify only `dispatch.py`. The test suite `test_dispatch.py` is frozen:
do not modify it or any other file.
