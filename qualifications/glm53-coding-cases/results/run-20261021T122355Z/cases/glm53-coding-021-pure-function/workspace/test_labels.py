from labels import plural, singular


def test_singular_strips_trailing_s():
    assert singular("accounts") == "account"


def test_singular_maps_ies_to_y():
    assert singular("policies") == "policy"


def test_plural_adds_s_to_plain_words():
    assert plural("account") == "accounts"


def test_plural_maps_consonant_y_to_ies():
    assert plural("policy") == "policies"


def test_plural_of_word_ending_in_s_adds_es():
    assert plural("address") == "addresses"


def test_plural_of_word_ending_in_x_adds_es():
    assert plural("box") == "boxes"
