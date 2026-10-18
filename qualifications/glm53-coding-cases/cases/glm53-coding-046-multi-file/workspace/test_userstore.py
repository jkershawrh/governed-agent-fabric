import inspect

import pytest

from models import User
from store import UserStore


def test_add_still_works():
    store = UserStore()
    assert store.add(User("u1", "Ada", "ada@example.com")) == 1


def test_user_round_trips_through_dict():
    user = User("u1", "Ada", "ada@example.com")
    assert User.from_dict(user.to_dict()) == user


def test_from_dict_rejects_missing_fields():
    with pytest.raises(ValueError):
        User.from_dict({"user_id": "u1", "name": "Ada"})


def test_from_dict_rejects_unknown_fields():
    with pytest.raises(ValueError):
        User.from_dict(
            {"user_id": "u1", "name": "Ada", "email": "a@x.com", "admin": True}
        )


def test_store_save_and_load_round_trip(tmp_path):
    store = UserStore()
    store.add(User("u1", "Ada", "ada@example.com"))
    store.add(User("u2", "Grace", "grace@example.com"))
    path = tmp_path / "users.json"
    store.save(path)

    restored = UserStore()
    restored.load(path)
    assert restored.all_users() == store.all_users()


def test_load_goes_through_from_dict():
    # The store must rebuild users via User.from_dict so the two modules
    # stay in sync; constructing User(...) directly here would drift.
    source = inspect.getsource(UserStore.load)
    assert "from_dict" in source
