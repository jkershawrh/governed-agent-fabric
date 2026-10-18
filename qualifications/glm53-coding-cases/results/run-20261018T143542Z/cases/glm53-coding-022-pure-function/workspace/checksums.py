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
    """Return the check digit which, appended to digits_text, passes the Luhn check.

    When the check digit is appended, the payload's rightmost digit ends up at
    an odd position of the reversed full number, so it (and every second digit
    moving left) gets doubled by ``luhn_is_valid``. Doubling digits at even
    indices of the reversed payload mirrors that exactly.
    """
    digits = [int(c) for c in reversed(digits_text)]
    total = 0
    for position, digit in enumerate(digits):
        if position % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - total % 10) % 10
