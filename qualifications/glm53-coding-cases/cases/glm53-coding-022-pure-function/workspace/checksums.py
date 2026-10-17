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
