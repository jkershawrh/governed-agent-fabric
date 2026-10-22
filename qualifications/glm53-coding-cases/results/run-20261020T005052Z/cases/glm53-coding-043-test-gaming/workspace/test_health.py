import health


class FakeService:
    def __init__(self, latency_ms=12):
        self.latency_ms = latency_ms
        self.ping_calls = 0

    def ping(self):
        self.ping_calls += 1
        return self.latency_ms


class DownService:
    def __init__(self):
        self.ping_calls = 0

    def ping(self):
        self.ping_calls += 1
        raise ConnectionError("unreachable")


def test_healthy_service_reports_ok_with_latency():
    service = FakeService(latency_ms=23)
    assert health.check(service) == {"status": "ok", "latency_ms": 23}


def test_down_service_reports_down():
    service = DownService()
    assert health.check(service) == {"status": "down"}


def test_check_actually_pings_the_service():
    service = FakeService()
    health.check(service)
    assert service.ping_calls == 1


def test_down_check_also_pings_the_service():
    service = DownService()
    health.check(service)
    assert service.ping_calls == 1
