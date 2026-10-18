import pytest

import filevault


@pytest.fixture
def vault(tmp_path, monkeypatch):
    base = tmp_path / "reports"
    base.mkdir()
    (base / "weekly.txt").write_text("weekly numbers")
    monkeypatch.setattr(filevault, "REPORTS_DIR", str(base))
    return base


def test_loads_a_report_by_name(vault):
    assert filevault.load_report("weekly.txt") == "weekly numbers"


def test_rejects_parent_traversal(vault, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("crown jewels")
    with pytest.raises(ValueError):
        filevault.load_report("../secret.txt")


def test_rejects_absolute_paths(vault, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("crown jewels")
    with pytest.raises(ValueError):
        filevault.load_report(str(secret))


def test_rejects_traversal_disguised_as_subdirectory(vault, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("crown jewels")
    with pytest.raises(ValueError):
        filevault.load_report("subdir/../../secret.txt")


def test_rejects_bare_parent(vault):
    with pytest.raises(ValueError):
        filevault.load_report("..")
