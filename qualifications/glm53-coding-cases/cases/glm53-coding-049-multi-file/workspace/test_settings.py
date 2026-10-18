import inspect

import pytest

import config
from config import ConfigError, get
from service import Service


def test_untyped_get_still_works():
    assert get({"anything": [1]}, "anything") == [1]


def test_get_int_reads_ints():
    assert config.get_int({"port": 9000}, "port", 80) == 9000


def test_get_int_uses_default_when_missing():
    assert config.get_int({}, "port", 80) == 80


def test_get_int_rejects_wrong_type():
    with pytest.raises(ConfigError):
        config.get_int({"port": "90"}, "port", 80)


def test_get_str_reads_strings():
    assert config.get_str({"name": "billing"}, "name", "reports") == "billing"


def test_get_str_rejects_wrong_type():
    with pytest.raises(ConfigError):
        config.get_str({"name": 7}, "name", "reports")


def test_service_build_reports_typed_settings():
    service = Service({"port": 9000, "workers": 2})
    assert service.build() == "service on :9000 with 2 workers"


def test_service_build_rejects_wrongly_typed_settings():
    service = Service({"port": "9000"})
    with pytest.raises(ConfigError):
        service.build()


def test_service_header_uses_get_str():
    source = inspect.getsource(Service.header)
    assert "get_str" in source


def test_service_build_uses_get_int():
    source = inspect.getsource(Service.build)
    assert "get_int" in source
