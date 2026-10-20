from settings import MAX_CONNECTIONS, REQUEST_TIMEOUT_SECONDS, RETRY_DELAY_SECONDS


def test_retry_delay_is_ten():
    assert RETRY_DELAY_SECONDS == 10


def test_request_timeout_unchanged():
    assert REQUEST_TIMEOUT_SECONDS == 30


def test_max_connections_unchanged():
    assert MAX_CONNECTIONS == 20
