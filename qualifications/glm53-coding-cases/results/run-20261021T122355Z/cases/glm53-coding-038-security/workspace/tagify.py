"""Release tag emitter used by the packaging step."""

import subprocess


def emit_tag(value):
    """Echo the release tag for the build log."""
    # Pass the tag as a single argv element with the shell disabled so
    # untrusted branch-name content is never interpreted by a shell:
    # semicolons, $(...), backticks, pipes, quotes, etc. stay inert.
    result = subprocess.run(
        ["echo", f"tag:{value}"],
        shell=False,
        capture_output=True,
        text=True,
    )
    out = result.stdout
    # Drop only the single newline appended by echo so the value is
    # returned verbatim (whitespace that is part of the value is kept).
    if out.endswith("\n"):
        out = out[:-1]
    return out
