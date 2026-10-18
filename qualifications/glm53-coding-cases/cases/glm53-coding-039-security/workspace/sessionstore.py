"""Session persistence for the web tier.

Sessions arrive as opaque blobs from the load balancer's sticky table.
"""

import pickle


def dump_session(session):
    """Serialize session data into a blob."""
    return pickle.dumps(session)


def load_session(blob):
    """Return the session data stored in a blob."""
    return pickle.loads(blob)
