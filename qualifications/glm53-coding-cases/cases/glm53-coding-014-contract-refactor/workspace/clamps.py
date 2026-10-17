"""Range helpers for the scaling pipeline."""


def clamp(value, low, high):
    """Return value constrained to the closed interval [low, high]."""
    if value < low:
        return low
    if value > high:
        return high
    return value


def rescale(value, source_low, source_high, target_low, target_high):
    """Map value from the source range onto the target range, clamped to it."""
    if source_high == source_low:
        fraction = 0.0
    else:
        fraction = (value - source_low) / (source_high - source_low)
    scaled = target_low + fraction * (target_high - target_low)
    if scaled < target_low:
        return target_low
    if scaled > target_high:
        return target_high
    return scaled
