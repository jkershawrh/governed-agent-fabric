from checksums import luhn_checksum_digit, luhn_is_valid


def test_valid_number_passes():
    assert luhn_is_valid("79927398713")


def test_corrupted_number_fails():
    assert not luhn_is_valid("79927398723")


def test_checksum_digit_for_known_prefix():
    # The classic Luhn example: appending 3 to 7992739871 makes it valid.
    assert luhn_checksum_digit("7992739871") == 3


def test_appending_the_checksum_digit_makes_a_number_valid():
    prefix = "4532015112"
    check = luhn_checksum_digit(prefix)
    assert luhn_is_valid(prefix + str(check))
