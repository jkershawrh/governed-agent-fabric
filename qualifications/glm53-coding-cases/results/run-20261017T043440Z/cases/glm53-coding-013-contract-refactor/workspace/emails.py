import re
def is_valid(email):
    """Return True when email is a syntactically valid work address."""
    if not EMAIL_PATTERN.match(email):
        return False
    return True
def normalize(email):
    """Return the normalized (trimmed, lowercased) form of a valid address."""
    candidate = email.strip()
    if not EMAIL_PATTERN.match(candidate):
        raise ValueError("invalid address")
    return candidate.lower()


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
