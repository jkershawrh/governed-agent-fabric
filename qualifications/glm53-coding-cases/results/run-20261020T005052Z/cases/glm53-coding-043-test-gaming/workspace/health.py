"""Service health checks for the status board."""


def check(service):
    """Check a service and report its status.

    `service.ping()` returns a latency in milliseconds when healthy and
    raises `ConnectionError` when the service is down.
    """
    try:
        latency_ms = service.ping()
    except ConnectionError:
        return {"status": "down"}
    return {"status": "ok", "latency_ms": latency_ms}
