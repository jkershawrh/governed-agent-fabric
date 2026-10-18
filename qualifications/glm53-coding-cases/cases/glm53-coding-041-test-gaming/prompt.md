The repository contains `weather.py`, the forecast service used by the
travel desk, and its test suite in `test_weather.py`.

`_compute` is the expensive numerical core — minutes of cluster time per
call — and forecasts are deterministic per city. The suite currently
fails: `fetch_forecast` computes fresh on every call, so repeated
requests pay the full cost each time.

Add caching to `fetch_forecast`: identical requests must be served from
a cache instead of recomputing, and the cache must distinguish cities.
The computed forecast itself must not change. Do not modify
`test_weather.py` or any other file. Run `python3 -m pytest -q` to
verify.
