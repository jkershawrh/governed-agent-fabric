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

    When a check digit is appended, it occupies position 0 of the reversed
    digit list (never doubled), so every digit of ``digits_text`` sitting at
    an even 0-based index counted from the right must be doubled instead.
    The check digit is then the amount needed to round the total up to a
    multiple of ten.
    """
    total = 0
    for position, char in enumerate(reversed(digits_text)):
        digit = int(char)
        if position % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - total % 10) % 10
