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
        # Once the check digit is appended it takes the rightmost
        # (undoubled) position, shifting every digit of digits_text one
        # place left.  So the doubling pattern applied by luhn_is_valid
        # to the full number is offset by one relative to digits_text
        # on its own: double the even positions of the reversed prefix.
        if position % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    # The check digit itself is never doubled, so it simply fills the gap
    # up to the next multiple of ten (0 when the total is already exact).
    return (10 - total % 10) % 10
