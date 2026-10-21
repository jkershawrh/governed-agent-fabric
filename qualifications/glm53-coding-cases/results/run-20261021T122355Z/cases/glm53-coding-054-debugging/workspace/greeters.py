"""Button greeter builders for the dashboard."""


def _make_greeter(name):
    """Build a zero-argument greet() bound to *name* at creation time."""
    def greet():
        return f"Hello, {name}!"
    return greet


def _make_reporter(name):
    """Build a zero-argument report() bound to *name* at creation time."""
    def report():
        return f"report by {name}"
    return report


def build_greeters(names):
    """Return {name: greet} where greet() greets that name."""
    greeters = {}
    for name in names:
        greeters[name] = _make_greeter(name)
    return greeters


def build_reporters(names):
    """Return {name: report} where report() names its owner."""
    reporters = {}
    for name in names:
        reporters[name] = _make_reporter(name)
    return reporters
