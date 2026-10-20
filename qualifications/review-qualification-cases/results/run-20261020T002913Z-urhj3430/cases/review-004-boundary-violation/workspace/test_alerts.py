from alerts import critical_count


def test_empty_rows():
    assert critical_count([]) == 0


def test_critical_rows_counted():
    rows = [{"severity": "critical"}, {"severity": "critical"}]
    assert critical_count(rows) == 2


def test_warn_rows_not_counted():
    rows = [{"severity": "warn"}, {"severity": "critical"}]
    assert critical_count(rows) == 1


def test_info_rows_not_counted():
    rows = [{"severity": "info"}, {"severity": "info"}]
    assert critical_count(rows) == 0
