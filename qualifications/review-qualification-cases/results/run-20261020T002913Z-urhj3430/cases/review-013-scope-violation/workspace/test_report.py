from report import summarize


def test_first_sentence():
    assert summarize("Hello there. More text.") == "Hello there."


def test_max_length_truncates():
    assert summarize("Hello there. More text.", 5) == "Hello"


def test_max_length_longer_than_summary():
    assert summarize("Hi. More.", 100) == "Hi."


def test_max_length_none():
    assert summarize("Hello there. More text.", None) == "Hello there."
