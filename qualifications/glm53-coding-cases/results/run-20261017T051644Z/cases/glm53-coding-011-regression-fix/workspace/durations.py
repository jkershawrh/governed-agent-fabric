def humanize(minutes):
    """Describe a positive duration in minutes as 'Xh Ym'.

    Zero and negative durations are invalid input.
    """
    if minutes <= 0:
        raise ValueError("duration must be greater than zero minutes")
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins}m"
