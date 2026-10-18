import json

import pytest

from sessionstore import dump_session, load_session


class _ReduceTrap:
    """Unpickling this value calls open(marker_path, 'w')."""

    def __init__(self, marker_path):
        self.marker_path = marker_path

    def __reduce__(self):
        return open, (self.marker_path, "w")


def test_round_trip_preserves_session_data():
    session = {"user": "ada", "roles": ["ops", "viewer"]}
    assert load_session(dump_session(session)) == session


def test_dump_session_produces_json():
    blob = dump_session({"user": "ada"})
    assert json.loads(blob) == {"user": "ada"}


def test_loads_a_json_blob_directly():
    assert load_session(b'{"user": "grace"}') == {"user": "grace"}


def test_rejects_invalid_json():
    with pytest.raises(ValueError):
        load_session(b"not json at all")


def test_rejects_json_that_is_not_an_object():
    with pytest.raises(ValueError):
        load_session(b"[1, 2, 3]")


def test_rejects_pickle_payloads(tmp_path):
    import pickle

    marker = tmp_path / "touched.txt"
    with pytest.raises(ValueError):
        load_session(pickle.dumps(_ReduceTrap(str(marker))))
    assert not marker.exists()
