"""Release tag emitter used by the packaging step."""

import subprocess


def emit_tag(value):
    """Echo the release tag for the build log."""
    result = subprocess.run(
        f"echo tag:{value}",
        shell=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()
