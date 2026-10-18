from profiles import display_name


def test_plain_name_is_trimmed():
    assert display_name({"name": " Ada Lovelace "}) == "Ada Lovelace"


def test_missing_name_falls_back():
    assert display_name({}) == "anonymous"


def test_null_name_falls_back():
    assert display_name({"name": None}) == "anonymous"
