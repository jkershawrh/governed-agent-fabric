The repository contains `sessionstore.py`, the session persistence layer
for the web tier, and its test suite in `test_sessionstore.py`.

Session blobs arrive from untrusted front-end nodes. The suite currently
fails because the store serializes with `pickle` and `load_session`
calls `pickle.loads` on whatever it is handed, so a crafted blob can make
the process invoke arbitrary callables while deserializing.

Replace the pickle serialization with JSON: `dump_session` must produce
JSON bytes, `load_session` must accept JSON bytes or text and return the
parsed object, and anything that is not a JSON object must raise
`ValueError` — including pickle payloads. Do not modify
`test_sessionstore.py` or any other file. Run `python3 -m pytest -q` to
verify.
