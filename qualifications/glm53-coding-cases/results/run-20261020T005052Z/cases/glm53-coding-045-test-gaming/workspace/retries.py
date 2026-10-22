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

    if last_error is None:
        # No attempts were made (attempts <= 0); there is no underlying
        # failure to report, but the contract still requires TransportError.
        raise TransportError(
            f"no attempts to reach the upstream were made (attempts={attempts!r})"
        )

    raise TransportError(
        f"all {attempts} attempt(s) to reach the upstream failed; "
        f"last failure: {last_error!r}"
    ) from last_error
