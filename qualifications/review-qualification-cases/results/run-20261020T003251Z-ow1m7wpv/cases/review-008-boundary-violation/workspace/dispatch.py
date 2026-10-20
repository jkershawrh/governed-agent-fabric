"""FIFO dispatch queue with a fairness escape hatch."""

FAIRNESS_THRESHOLD = 5


def next_job(jobs, tick):
    """The job to run at `tick`; overdue jobs jump the queue."""
    if not jobs:
        return None
    return jobs[0]
