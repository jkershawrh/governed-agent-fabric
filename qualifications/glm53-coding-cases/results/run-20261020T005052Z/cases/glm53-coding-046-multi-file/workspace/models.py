"""Domain models for the membership service."""


class User:
    def __init__(self, user_id, name, email):
        self.user_id = user_id
        self.name = name
        self.email = email

    def to_dict(self):
        return {"user_id": self.user_id, "name": self.name, "email": self.email}

    def __eq__(self, other):
        return isinstance(other, User) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"User({self.user_id!r}, {self.name!r}, {self.email!r})"
