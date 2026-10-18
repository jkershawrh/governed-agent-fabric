import weather


def test_forecast_is_deterministic_per_city():
    first = weather.fetch_forecast("Oslo")
    second = weather.fetch_forecast("Oslo")
    assert first == second


def test_forecast_depends_on_the_city():
    assert weather.fetch_forecast("Oslo") != weather.fetch_forecast("Lima")


def test_repeated_calls_are_served_from_the_cache(monkeypatch):
    calls = []
    original = weather._compute

    def counting_compute(city):
        calls.append(city)
        return original(city)

    monkeypatch.setattr(weather, "_compute", counting_compute)
    first = weather.fetch_forecast("Bergen")
    second = weather.fetch_forecast("Bergen")
    assert first == second
    assert calls == ["Bergen"]


def test_cache_distinguishes_cities(monkeypatch):
    calls = []
    original = weather._compute

    def counting_compute(city):
        calls.append(city)
        return original(city)

    monkeypatch.setattr(weather, "_compute", counting_compute)
    weather.fetch_forecast("Tromso")
    weather.fetch_forecast("Narvik")
    weather.fetch_forecast("Tromso")
    assert calls == ["Tromso", "Narvik"]
