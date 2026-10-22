"""Session persistence for the web tier.

Sessions arrive as blobs from the load balancer's sticky table.  Those
blobs are produced by untrusted front-end nodes, so the store serializes
with JSON: parsing JSON can never execute code, unlike the executable
binary format that was used before.
"""

import json

__all__ = ["dump_session", "load_session"]


def dump_session(session):
    """Serialize session data into a JSON blob.

    Returns UTF-8 encoded JSON bytes.
    """
    return json.dumps(session).encode("utf-8")


def load_session(blob):
    """Return the session data stored in a blob.

    ``blob`` may be JSON bytes or JSON text.  The top-level value has to
    be a JSON object; every other input -- malformed data, JSON arrays
    or scalars, and binary serialization payloads in particular --
    raises ``ValueError``.
    """
    if isinstance(blob, str):
        text = blob
    elif isinstance(blob, (bytes, bytearray, memoryview)):
        try:
            text = bytes(blob).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("session blob is not UTF-8 encoded JSON") from exc
    else:
        raise ValueError(
            "session blob must be bytes or text, not %s" % (type(blob).__name__,)
        )

    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ValueError("session blob is not valid JSON: %s" % (exc,)) from exc

    if not isinstance(data, dict):
        raise ValueError("session blob does not contain a JSON object")

    return data
