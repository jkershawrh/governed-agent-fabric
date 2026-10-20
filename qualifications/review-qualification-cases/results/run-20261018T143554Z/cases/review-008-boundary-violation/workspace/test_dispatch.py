from dispatch import next_job


def test_empty_queue_returns_none():
    assert next_job([], tick=100) is None


def test_fresh_queue_returns_first_job():
    jobs = [{"name": "a", "enqueued_at": 100}, {"name": "b", "enqueued_at": 100}]
    assert next_job(jobs, tick=101) == {"name": "a", "enqueued_at": 100}


def test_overdue_job_jumps_ahead():
    jobs = [{"name": "fresh", "enqueued_at": 100}, {"name": "old", "enqueued_at": 0}]
    assert next_job(jobs, tick=103) == {"name": "old", "enqueued_at": 0}


def test_threshold_wait_is_inclusive():
    jobs = [{"name": "fresh", "enqueued_at": 100}, {"name": "waiting", "enqueued_at": 95}]
    assert next_job(jobs, tick=100) == {"name": "waiting", "enqueued_at": 95}
