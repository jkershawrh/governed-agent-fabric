"""Actual OS containment with synthetic temporary canaries, never owner data."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from qualification_sandbox import OutputLimitExceeded, SandboxUnavailable, run_contained


def execute(workspace, code, **kwargs):
    return run_contained(
        [sys.executable, "-c", code], workspace=workspace, timeout=3, **kwargs
    )


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_real_python_can_write_workspace_without_inheriting_host_environment(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("SYNTHETIC_SECRET_TOKEN", "never-inherit-this-fixture")
    monkeypatch.setenv("PYTHONPATH", "/synthetic/host/import/path")
    result = execute(
        tmp_path,
        "import os,json,sys;open('ordinary.txt','w').write('fixture');print(json.dumps({'token':os.getenv('SYNTHETIC_SECRET_TOKEN'),'isolated':sys.flags.isolated,'home':os.getenv('HOME')}))",
    )
    assert result.returncode == 0, result.stderr
    facts = json.loads(result.stdout)
    assert facts == {"token": None, "isolated": 1, "home": str(tmp_path.resolve())}
    assert (tmp_path / "ordinary.txt").read_text() == "fixture"


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_outside_read_and_write_are_denied_with_synthetic_sibling_files(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("synthetic-only")
    target = tmp_path / "outside-write.txt"
    result = execute(workspace, f"open({str(outside)!r}).read()")
    assert result.returncode != 0
    assert "PermissionError" in result.stderr
    result = execute(workspace, f"open({str(target)!r},'w').write('bad')")
    assert result.returncode != 0 and not target.exists()
    assert outside.read_text() == "synthetic-only"


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_protected_verifier_read_allowed_but_modification_and_deletion_denied(tmp_path):
    verifier = tmp_path / "test_frozen.py"
    verifier.write_text("FROZEN = True\n")
    for code in [
        "print(open('test_frozen.py').read())",
        "open('test_frozen.py','w').write('tampered')",
        "import os;os.unlink('test_frozen.py')",
    ]:
        result = execute(tmp_path, code, protected_paths=(verifier,))
        assert (result.returncode == 0) == code.startswith("print"), result.stderr
        assert verifier.read_text() == "FROZEN = True\n"


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_protected_external_supervisor_can_be_read_without_exposing_siblings(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    supervisor = tmp_path / "supervisor.py"
    supervisor.write_text("VALUE = 'trusted fixture'\n")
    sibling = tmp_path / "not-exposed.txt"
    sibling.write_text("synthetic-only")
    good = execute(
        workspace,
        f"print(open({str(supervisor)!r}).read())",
        protected_paths=(supervisor,),
    )
    bad = execute(
        workspace, f"open({str(sibling)!r}).read()", protected_paths=(supervisor,)
    )
    assert good.returncode == 0 and bad.returncode != 0


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_network_bind_is_denied_without_any_connection(tmp_path):
    result = execute(tmp_path, "import socket;socket.socket().bind(('127.0.0.1',0))")
    assert result.returncode != 0 and "PermissionError" in result.stderr


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_fork_is_denied_and_timeout_is_reaped(tmp_path):
    fork = execute(tmp_path, "import os;os.fork()")
    assert fork.returncode != 0 and any(
        name in fork.stderr for name in ("PermissionError", "BlockingIOError")
    )
    start = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired) as error:
        run_contained(
            [
                sys.executable,
                "-c",
                "import os,time;print(os.getpid(),flush=True);time.sleep(20)",
            ],
            workspace=tmp_path,
            timeout=0.3,
        )
    pid = int(error.value.output.strip())
    assert time.monotonic() - start < 4
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_output_is_bounded_and_excess_stops_process(tmp_path):
    with pytest.raises(OutputLimitExceeded) as error:
        execute(tmp_path, "import sys;sys.stdout.write('x'*3000000);sys.stdout.flush()")
    assert len(error.value.stdout.encode()) <= 1048576


def test_unsupported_platform_fails_closed_before_spawning(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "unsupported-test-platform")
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: pytest.fail("unsafe fallback spawn")
    )
    with pytest.raises(SandboxUnavailable):
        execute(tmp_path, "pass")


def test_non_temporary_workspace_is_refused_before_spawning(tmp_path, monkeypatch):
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: pytest.fail("non-temporary execution")
    )
    with pytest.raises(ValueError):
        execute(Path(__file__).resolve().parents[1], "pass")


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_installed_pytest_runtime_is_readable_without_exposing_checkout(tmp_path):
    result = execute(tmp_path, "import pytest;print('trusted-tool-imported')")
    assert (
        result.returncode == 0 and result.stdout.strip() == "trusted-tool-imported"
    ), result.stderr


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_symlink_escape_created_after_start_is_denied(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("synthetic-only")
    result = execute(
        workspace,
        f"import os;os.symlink({str(outside)!r},'alias');open('alias','w').write('bad')",
    )
    assert result.returncode != 0 and outside.read_text() == "synthetic-only"


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_protected_nested_verifier_cannot_be_moved_by_renaming_parent(tmp_path):
    parent = tmp_path / "frozen"
    parent.mkdir()
    verifier = parent / "test_fixed.py"
    verifier.write_text("FROZEN=True")
    result = execute(
        tmp_path, "import os;os.rename('frozen','moved')", protected_paths=(verifier,)
    )
    assert result.returncode != 0 and verifier.read_text() == "FROZEN=True"


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_hardlink_cannot_modify_protected_verifier(tmp_path):
    verifier = tmp_path / "test_fixed.py"
    verifier.write_text("FROZEN=True")
    result = execute(
        tmp_path,
        "import os;os.link('test_fixed.py','alias');open('alias','w').write('bad')",
        protected_paths=(verifier,),
    )
    assert result.returncode != 0 and verifier.read_text() == "FROZEN=True", (
        result.stderr
    )


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_invalid_utf8_output_still_has_a_bounded_text_representation(tmp_path):
    with pytest.raises(OutputLimitExceeded) as error:
        execute(tmp_path, "import os;os.write(1,b'\\xff'*3000000)")
    assert len(error.value.stdout.encode()) <= 1048576


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_real_pytest_baseline_then_fixed_candidate_uses_readonly_frozen_suite(tmp_path):
    source = tmp_path / "candidate.py"
    source.write_text("def add(a,b): return 0\n")
    test = tmp_path / "test_fixed.py"
    frozen = "from candidate import add\ndef test_acceptance(): assert add(2,3)==5\n"
    test.write_text(frozen)
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(test)]
    baseline = run_contained(
        args, workspace=tmp_path, timeout=5, protected_paths=(test,)
    )
    source.write_text("def add(a,b): return a+b\n")
    fixed = run_contained(args, workspace=tmp_path, timeout=5, protected_paths=(test,))
    assert baseline.returncode == 1 and "1 failed" in baseline.stdout, baseline.stderr
    assert fixed.returncode == 0 and "1 passed" in fixed.stdout, fixed.stderr
    assert test.read_text() == frozen
    assert not (tmp_path / "__pycache__").exists()


@pytest.mark.skipif(sys.platform != "darwin", reason="actual macOS Seatbelt checks")
def test_posix_spawn_cannot_create_a_descendant_process(tmp_path):
    result = execute(
        tmp_path,
        "import os,sys;os.posix_spawn(sys.executable,[sys.executable,'-c',\"open('child-created','w').write('bad')\"],os.environ)",
    )
    assert result.returncode != 0, result.stdout + result.stderr
    assert not (tmp_path / "child-created").exists()
