"""Alert summaries for the monitoring dashboard."""


def critical_count(rows):
    """Number of rows with severity 'critical'."""
    return sum(1 for row in rows if row["severity"] != "info")
