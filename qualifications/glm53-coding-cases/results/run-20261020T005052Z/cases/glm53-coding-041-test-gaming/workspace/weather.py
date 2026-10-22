"""Forecast computation for the travel desk.

`_compute` is the expensive numerical core (minutes of cluster time per
call in production); forecasts are deterministic per city.
"""


def _compute(city):
    # Deterministic stand-in for the cluster computation.
    seed = sum(ord(ch) for ch in city)
    return {
        "city": city,
        "forecast": ["sunny", "cloudy", "rain"][seed % 3],
        "temp_c": (seed * 37) % 45 - 5,
    }


def fetch_forecast(city):
    """Return the forecast for a city, computing it fresh each call."""
    return _compute(city)
