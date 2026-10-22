"""Mass unit conversions for the recipe service."""

_RATIOS = {"mg": 0.001, "g": 1.0, "kg": 1000.0}


def convert(value, frm, to):
    """Convert a mass between supported units."""
    if frm not in _RATIOS or to not in _RATIOS:
        raise ValueError(f"unsupported unit pair: {frm}->{to}")
    return value * _RATIOS[frm] / _RATIOS[to]
