import threading

from ratelimit import WindowLimiter


def hammer(limiter, threads):
    granted = []
    lock = threading.Lock()

    def worker():
        if limiter.allow():
            with lock:
                granted.append(1)

    pool = [threading.Thread(target=worker) for _ in range(threads)]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    return len(granted)


def test_single_threaded_admission_is_exact():
    limiter = WindowLimiter(limit=5)
    results = [limiter.allow() for _ in range(7)]
    assert results == [True] * 5 + [False] * 2


def test_concurrent_admission_respects_the_limit():
    limiter = WindowLimiter(limit=5)
    assert hammer(limiter, threads=16) == 5


def test_concurrent_admission_stays_capped_across_rounds():
    limiter = WindowLimiter(limit=3)
    total = 0
    for _round in range(3):
        total += hammer(limiter, threads=8)
    assert total == 3
