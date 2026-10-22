"""Label helpers for the catalog views."""

_VOWELS = "aeiou"


def singular(label):
    """Return the singular form of a simple plural label."""
    if label.endswith("ies"):
        return label[:-3] + "y"
    if label.endswith("s") and not label.endswith("ss"):
        return label[:-1]
    return label


def plural(label):
    """Return the plural form of a simple singular label.

    Rules:
    - A word ending in a consonant followed by "y" becomes "...ies".
    - A word ending in "s" or "x" gains "es".
    - Any other word gains "s".
    """
    if len(label) > 1 and label.endswith("y") and label[-2].lower() not in _VOWELS:
        return label[:-1] + "ies"
    if label.endswith("s") or label.endswith("x"):
        return label + "es"
    return label + "s"
