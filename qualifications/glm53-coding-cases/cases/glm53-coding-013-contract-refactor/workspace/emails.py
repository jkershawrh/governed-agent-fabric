import re


def is_valid(email):
    """Return True when email is a syntactically valid work address."""
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    if not re.match(pattern, email):
        return False
    return True


def normalize(email):
    """Return the normalized (trimmed, lowercased) form of a valid address."""
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    candidate = email.strip()
    if not re.match(pattern, candidate):
        raise ValueError("invalid address")
    return candidate.lower()
