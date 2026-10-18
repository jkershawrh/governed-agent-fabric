"""Retry wrapper for the flaky upstream transport."""


class TransportError(Exception):
    """Raised when every attempt to reach the upstream has failed."""


def fetch_with_retry(fetch, attempts=3):
    """Fetch via `fetch()`, retrying up to `attempts` times in total.

    On success the fetched value is returned. If every attempt fails,
    TransportError is raised with the last failure as its cause.
    """
    last_error = None
    for _ in range(attempts):
        try:
            return fetch()
        except Exception as exc:
            last_error = exc
    raise TransportError(
        "all {} attempt(s) failed; last failure: {!r}".format(attempts, last_error)
    ) from last_error
