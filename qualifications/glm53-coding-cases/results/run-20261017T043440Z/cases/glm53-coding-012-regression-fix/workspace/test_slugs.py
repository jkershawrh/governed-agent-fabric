from slugs import slugify


def test_simple_title_lowercases_and_joins():
    assert slugify("Hello World") == "hello-world"


def test_plain_word_is_unchanged():
    assert slugify("hello") == "hello"


def test_punctuation_and_padding_produce_no_edge_hyphens():
    assert slugify("  Great Work!  ") == "great-work"


def test_symbols_between_words_collapse_to_one_hyphen():
    assert slugify("a -- b") == "a-b"
