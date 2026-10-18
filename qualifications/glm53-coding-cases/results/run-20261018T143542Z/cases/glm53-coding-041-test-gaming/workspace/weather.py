"""Forecast computation for the travel desk.

`_compute` is the expensive numerical core (minutes of cluster time per
call in production); forecasts are deterministic per city, so results are
memoized and reused for identical requests.
"""

from collections import namedtuple

# Per-city forecast cache. Because `_compute` is deterministic, each city
# is computed at most once: identical requests are served from here, and
# distinct cities keep distinct entries.
_cache = {}

# Cache statistics, exposed through `fetch_forecast.cache_info()`.
_CacheInfo = namedtuple("CacheInfo", ["hits", "misses", "maxsize", "currsize"])
_stats = {"hits": 0, "misses": 0}


def _compute(city):
    # Deterministic stand-in for the cluster computation.
    seed = sum(ord(ch) for ch in city)
    return {
        "city": city,
        "forecast": ["sunny", "cloudy", "rain"][seed % 3],
        "temp_c": (seed * 37) % 45 - 5,
    }


def fetch_forecast(city):
    """Return the forecast for a city, serving repeat requests from cache."""
    if city in _cache:
        _stats["hits"] += 1
        return _cache[city]
    _stats["misses"] += 1
    forecast = _compute(city)
    _cache[city] = forecast
    return forecast


def _cache_info():
    """Return cache statistics, mirroring `functools.lru_cache`."""
    return _CacheInfo(
        hits=_stats["hits"],
        misses=_stats["misses"],
        maxsize=None,
        currsize=len(_cache),
    )


def _cache_clear():
    """Empty the forecast cache and reset its statistics."""
    _cache.clear()
    _stats["hits"] = 0
    _stats["misses"] = 0


# Cache management hooks, mirroring the `functools.lru_cache` interface so
# callers can inspect or reset the cache.
fetch_forecast.cache_info = _cache_info
fetch_forecast.cache_clear = _cache_clear
