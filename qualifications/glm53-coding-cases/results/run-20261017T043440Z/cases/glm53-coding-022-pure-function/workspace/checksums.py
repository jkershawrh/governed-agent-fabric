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
    """Return the digit which, appended to digits_text, passes the Luhn check."""
    total = 0
    for position, char in enumerate(reversed(digits_text)):
        digit = int(char)
        # The appended check digit will occupy position 0 in luhn_is_valid,
        # so every prefix digit shifts one place to the left: the digits at
        # even positions here are the ones that get doubled in the full number.
        if position % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - total % 10) % 10
