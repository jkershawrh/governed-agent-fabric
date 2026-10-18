from tags import normalize, slugify


def test_normalize_collapses_and_lowercases():
    assert normalize("  Hello   World ") == "hello world"


def test_slugify_simple():
    assert slugify("Hello World") == "hello-world"


def test_slugify_strips_punctuation():
    assert slugify("Hello, World!") == "hello-world"


def test_slugify_trims_hyphens():
    assert slugify("  --round trip--  ") == "round-trip"
