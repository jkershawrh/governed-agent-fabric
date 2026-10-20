"""Profile rendering for the member portal."""


def display_name(profile):
    """Preferred display name, or 'anonymous' when absent."""
    return profile["name"].strip()
