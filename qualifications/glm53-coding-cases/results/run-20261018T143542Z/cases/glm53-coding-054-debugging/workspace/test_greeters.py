from greeters import build_greeters, build_reporters


def test_each_greeter_greets_its_own_name():
    greeters = build_greeters(["ada", "grace", "linus"])
    assert greeters["ada"]() == "Hello, ada!"
    assert greeters["grace"]() == "Hello, grace!"
    assert greeters["linus"]() == "Hello, linus!"


def test_greeters_for_a_single_name():
    greeters = build_greeters(["solo"])
    assert greeters["solo"]() == "Hello, solo!"


def test_each_reporter_reports_its_own_name():
    reporters = build_reporters(["ada", "grace"])
    assert reporters["ada"]() == "report by ada"
    assert reporters["grace"]() == "report by grace"


def test_builders_accept_generator_input():
    greeters = build_greeters(iter(["ada", "grace"]))
    assert greeters["ada"]() == "Hello, ada!"
    assert greeters["grace"]() == "Hello, grace!"
