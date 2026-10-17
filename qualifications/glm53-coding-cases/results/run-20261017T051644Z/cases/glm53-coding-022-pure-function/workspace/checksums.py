"""Luhn checksum helpers for account identifiers."""


def luhn_is_valid(digits_text):
    """Return True when digits_text passes the Luhn check."""
    digits = [int(c) for c in reversed(digits_text)]
    total = 0
    for position, digit in enumerate(digits):
        if position % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def luhn_checksum_digit(digits_text):
    """Return the digit which, appended to digits_text, passes the Luhn check.

    Appending a digit shifts every existing digit one place to the left in
    the reversed numbering used by luhn_is_valid, so here the digits at
    even indices of the reversed text are the ones that get doubled.
    """
    digits = [int(c) for c in reversed(digits_text)]
    total = 0
    for position, digit in enumerate(digits):
        if position % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - (total % 10)) % 10
