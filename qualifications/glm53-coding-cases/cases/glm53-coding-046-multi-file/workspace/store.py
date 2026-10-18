"""JSON-backed store for membership users."""

import json

from models import User


class UserStore:
    def __init__(self):
        self._users = []

    def add(self, user):
        self._users.append(user)
        return len(self._users)

    def save(self, path):
        with open(path, "w") as stream:
            json.dump([u.to_dict() for u in self._users], stream)

    def all_users(self):
        return list(self._users)
