"""Button greeter builders for the dashboard."""


def build_greeters(names):
    """Return {name: greet} where greet() greets that name."""
    greeters = {}
    for name in names:
        greeters[name] = lambda: f"Hello, {name}!"
    return greeters


def build_reporters(names):
    """Return {name: report} where report() names its owner."""
    reporters = {}
    for name in names:
        reporters[name] = lambda: f"report by {name}"
    return reporters
