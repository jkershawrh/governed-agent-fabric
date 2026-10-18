"""Session persistence for the web tier.

Sessions arrive as opaque blobs from the load balancer's sticky table.
Those blobs originate on untrusted front-end nodes, so they are only
ever parsed as JSON: pickle is never used, which means a crafted blob
cannot make this process invoke arbitrary callables while
deserializing.
"""

import json


def dump_session(session):
    """Serialize session data into a blob of JSON bytes."""
    return json.dumps(session).encode("utf-8")


def load_session(blob):
    """Return the session data stored in a blob.

    ``blob`` may be JSON bytes or JSON text.  It must decode to a JSON
    object; anything else -- malformed input, JSON values that are not
    objects (arrays, strings, numbers, booleans, null), and pickle
    payloads -- raises ``ValueError``.
    """
    if isinstance(blob, (bytes, bytearray)):
        try:
            blob = blob.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("session blob is not valid JSON text") from exc
    elif not isinstance(blob, str):
        raise ValueError(
            "session blob must be JSON bytes or text, not %s" % type(blob).__name__
        )

    try:
        session = json.loads(blob)
    except ValueError as exc:
        raise ValueError("session blob is not valid JSON: %s" % (exc,)) from exc

    if not isinstance(session, dict):
        raise ValueError("session blob is not a JSON object")

    return session
