"""Report file access for the self-serve portal.

Reports live under REPORTS_DIR; portal users choose a report by name.
"""

import os

REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")


def load_report(name):
    """Return the text of the named report.

    ``name`` comes from untrusted portal users, so it is validated before
    anything is opened: absolute paths are rejected, and the name must
    resolve to a location inside REPORTS_DIR.  Any other name raises
    ValueError.
    """
    if os.path.isabs(name):
        raise ValueError(
            "report name must not be an absolute path: {!r}".format(name)
        )

    target = os.path.join(REPORTS_DIR, name)
    reports_root = os.path.realpath(REPORTS_DIR)
    resolved = os.path.realpath(target)

    if not resolved.startswith(reports_root + os.sep):
        raise ValueError(
            "report name must resolve inside the reports directory: {!r}".format(name)
        )

    with open(target) as stream:
        return stream.read()
