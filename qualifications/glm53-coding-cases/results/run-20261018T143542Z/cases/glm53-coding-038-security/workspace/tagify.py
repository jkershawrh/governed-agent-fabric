"""Release tag emitter used by the packaging step."""

import subprocess


def emit_tag(value):
    """Echo the release tag for the build log."""
    result = subprocess.run(
        ["echo", f"tag:{value}"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()
