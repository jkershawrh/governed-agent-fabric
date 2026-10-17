"""Label helpers for the catalog views."""
def singular(label):
    """Return the singular form of a simple plural label."""
    if label.endswith("ies"):
        return label[:-3] + "y"
    if label.endswith("s") and not label.endswith("ss"):
        return label[:-1]
    return label


VOWELS = "aeiou"


def plural(label):
    """Return the plural form of a simple singular label.

    Plain words gain "s", words ending in "s" or "x" gain "es", and
    words ending in a consonant followed by "y" turn the "y" into
    "ies". Words ending in a vowel followed by "y" simply gain "s".
    """
    if label.endswith("s") or label.endswith("x"):
        return label + "es"
    if label.endswith("y") and len(label) > 1 and label[-2] not in VOWELS:
        return label[:-1] + "ies"
    return label + "s"
