"""Human-readable durations for the activity feed."""
def humanize(minutes):
    """Describe a positive duration in minutes as 'Xh Ym'.

    Zero and negative durations are invalid input.
    """
    if minutes <= 0:
        raise ValueError(f"duration must be positive, got {minutes}")
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins}m"
