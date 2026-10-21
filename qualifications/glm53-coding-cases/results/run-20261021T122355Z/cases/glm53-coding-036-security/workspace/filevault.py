"""Report file access for the self-serve portal.

Reports live under REPORTS_DIR; portal users choose a report by name.
"""

import os

REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")


def _is_inside(root, path):
    """Return True when *path* is strictly contained in *root*."""
    root = os.path.normcase(root)
    path = os.path.normcase(path)
    return path.startswith(root + os.sep)


def load_report(name):
    """Return the text of the named report.

    ``name`` comes from portal users and is therefore untrusted: absolute
    paths and names whose resolved location falls outside REPORTS_DIR
    are rejected with ValueError.
    """
    if os.path.isabs(name):
        raise ValueError(
            "report name must not be an absolute path: {!r}".format(name)
        )

    root = os.path.realpath(REPORTS_DIR)
    target = os.path.realpath(os.path.join(REPORTS_DIR, name))

    if not _is_inside(root, target):
        raise ValueError(
            "report name {!r} resolves outside the reports directory".format(name)
        )

    with open(target) as stream:
        return stream.read()
