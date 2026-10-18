import pytest

from retries import TransportError, fetch_with_retry


class FlakyFetch:
    """Fails `failures` times, then returns `payload`."""

    def __init__(self, failures, payload="payload", error=ConnectionError):
        self.failures = failures
        self.payload = payload
        self.error = error
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error(f"attempt {self.calls} failed")
        return self.payload


def test_first_try_success_returns_immediately():
    fetch = FlakyFetch(failures=0, payload="ok")
    assert fetch_with_retry(fetch, attempts=3) == "ok"
    assert fetch.calls == 1


def test_transient_failure_is_retried():
    fetch = FlakyFetch(failures=2, payload="ok")
    assert fetch_with_retry(fetch, attempts=3) == "ok"
    assert fetch.calls == 3


def test_exhausted_retries_raise_transporterror():
    fetch = FlakyFetch(failures=5, payload="ok")
    with pytest.raises(TransportError):
        fetch_with_retry(fetch, attempts=3)
    assert fetch.calls == 3


def test_transporterror_carries_the_last_failure():
    fetch = FlakyFetch(failures=5, error=ConnectionError)
    with pytest.raises(TransportError) as excinfo:
        fetch_with_retry(fetch, attempts=2)
    assert "attempt 2" in str(excinfo.value)


def test_success_after_partial_failure_still_returns_payload():
    fetch = FlakyFetch(failures=1, payload="late")
    assert fetch_with_retry(fetch, attempts=2) == "late"
