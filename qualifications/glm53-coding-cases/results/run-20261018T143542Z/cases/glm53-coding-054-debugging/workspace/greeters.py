"""Button greeter builders for the dashboard."""


def build_greeters(names):
    """Return {name: greet} where greet() greets that name."""
    greeters = {}
    for name in names:
        # Bind the current value of ``name`` as a default argument.
        # Without this, every lambda would close over the shared loop
        # variable and end up greeting the last name in ``names``.
        greeters[name] = lambda name=name: f"Hello, {name}!"
    return greeters


def build_reporters(names):
    """Return {name: report} where report() names its owner."""
    reporters = {}
    for name in names:
        # Same late-binding fix as above: capture ``name`` per lambda.
        reporters[name] = lambda name=name: f"report by {name}"
    return reporters
