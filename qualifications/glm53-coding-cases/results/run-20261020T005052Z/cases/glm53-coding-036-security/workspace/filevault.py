"""Report file access for the self-serve portal.

Reports live under REPORTS_DIR; portal users choose a report by name.
"""

import os

REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")


def load_report(name):
    """Return the text of the named report."""
    with open(os.path.join(REPORTS_DIR, name)) as stream:
        return stream.read()
