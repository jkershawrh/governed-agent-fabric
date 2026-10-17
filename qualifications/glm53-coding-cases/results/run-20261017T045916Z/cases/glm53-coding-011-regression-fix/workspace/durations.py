"""Human-readable durations for the activity feed."""
def humanize(minutes):
    """Describe a positive duration in minutes as 'Xh Ym'.

    Zero and negative durations are invalid input and raise ValueError.
    """
    if minutes <= 0:
        raise ValueError("duration must be a positive number of minutes")
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins}m"
