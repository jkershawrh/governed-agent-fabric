"""Fail-closed OS containment for hostile qualification Python.

This protects the host, not pytest's in-memory result stream from code imported
into that same interpreter. A normal exit or output file is not authenticated
verifier completion. Use an independent trusted judge before exporting trust.
Linux/other hosts refuse until an enforced implementation is supplied; there is
no unrestricted subprocess fallback. Current macOS execution is single-process
(fork is denied), with process-group cleanup as a further timeout precaution.
"""

from __future__ import annotations

import json
import math
import os
import selectors
import signal
import stat
import subprocess
import sys
import sysconfig
import tempfile
import time
from pathlib import Path

MAX_OUTPUT_BYTES = 1_048_576
MAX_FILE_BYTES = 16 * 1_048_576


class SandboxUnavailable(RuntimeError):
    """No enforced supported sandbox is available; execution did not fall back."""


class OutputLimitExceeded(subprocess.SubprocessError):
    def __init__(self, stdout: str, stderr: str):
        super().__init__("Qualification output exceeded its containment bound")
        self.stdout, self.stderr = stdout, stderr


def _workspace(value: Path) -> Path:
    path = Path(value).resolve(strict=True)
    roots = {Path(tempfile.gettempdir()).resolve(), Path("/private/tmp").resolve()}
    if not path.is_dir() or not any(
        path != root and path.is_relative_to(root) for root in roots
    ):
        raise ValueError("A dedicated temporary qualification workspace is required")
    info = path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o022:
        raise ValueError("An owner-controlled qualification workspace is required")
    for count, entry in enumerate(path.rglob("*"), start=1):
        if count > 10000:
            raise ValueError("Qualification workspace inventory exceeds10000 entries")
        info = entry.lstat()
        if entry.is_symlink() or not (
            stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)
        ):
            raise ValueError("Workspace aliases and special files are not supported")
        if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise ValueError("Hard-linked qualification files are not supported")
    return path


def _protected(paths: tuple[Path, ...]) -> tuple[Path, ...]:
    if not isinstance(paths, tuple):
        raise TypeError("Protected verifier paths must be an explicit tuple")
    result = []
    for value in paths:
        path = Path(value)
        if not path.is_absolute() or path.is_symlink():
            raise ValueError("Canonical protected verifier paths are required")
        path = path.resolve(strict=True)
        info = path.stat()
        if not (path.is_dir() or stat.S_ISREG(info.st_mode)) or (
            path.is_file() and info.st_nlink != 1
        ):
            raise ValueError("Protected verifier aliases are not supported")
        result.append(path)
    return tuple(sorted(set(result)))


def _runtime_paths() -> tuple[Path, ...]:
    """Read runtime/tool libraries, never the encompassing HOME or checkout."""
    paths = {Path(sys.base_prefix).resolve() / "lib"}
    for key in ("stdlib", "platstdlib", "purelib", "platlib"):
        value = sysconfig.get_path(key)
        if value:
            paths.add(Path(value).resolve())
    return tuple(sorted(path for path in paths if path.exists()))


def _profile(workspace: Path, executable: Path, protected: tuple[Path, ...]) -> str:
    quote = json.dumps
    system = tuple(
        Path(p)
        for p in ("/System/Library", "/usr/lib", "/usr/share", "/private/var/db/dyld")
    )
    directories = (*system, *_runtime_paths(), workspace)
    reads = " ".join("(subpath " + quote(str(p)) + ")" for p in directories)
    reads += " " + " ".join(
        ("(subpath " if p.is_dir() else "(literal ") + quote(str(p)) + ")"
        for p in protected
    )
    exact = {
        executable,
        Path(sys.executable).absolute(),
        Path(sys.prefix) / "pyvenv.cfg",
        Path("/dev/null"),
        Path("/dev/random"),
        Path("/dev/urandom"),
        Path("/"),
        Path("/System"),
        Path("/Library"),
        Path("/Library/Developer"),
    }
    framework = sysconfig.get_config_var("PYTHONFRAMEWORK")
    if isinstance(framework, str) and framework:
        binary = Path(sys.base_prefix) / framework
        if binary.is_file():
            exact.add(binary.resolve())
    entry = Path(sys.executable).absolute()
    for _ in range(16):
        exact.add(entry)
        if not entry.is_symlink():
            break
        target = Path(os.readlink(entry))
        entry = target if target.is_absolute() else entry.parent / target
    else:
        raise SandboxUnavailable("Host interpreter symlink chain exceeds its bound")
    reads += " " + " ".join("(literal " + quote(str(p)) + ")" for p in sorted(exact))
    ancestors = {
        parent for path in (*directories, *protected, *exact) for parent in path.parents
    }
    metadata = " ".join("(literal " + quote(str(p)) + ")" for p in sorted(ancestors))
    write_denials = []
    for path in protected:
        kind = "subpath" if path.is_dir() else "literal"
        write_denials.append(
            "(deny file-write* (" + kind + " " + quote(str(path)) + "))"
        )
        # Keep a protected subtree's name stable without denying ordinary sibling
        # file creation in a shared workspace directory.
        for ancestor in path.parents:
            if ancestor == workspace or not ancestor.is_relative_to(workspace):
                break
            write_denials.append(
                "(deny file-write-unlink (literal " + quote(str(ancestor)) + "))"
            )
    return (
        "(version 1)(deny default)"
        "(allow process-exec (literal " + quote(str(executable)) + "))"
        "(allow sysctl-read)(allow process-info* (target self))"
        "(allow file-read-metadata " + metadata + ")"
        "(allow file-read* " + reads + ")"
        "(allow file-map-executable " + reads + ")"
        "(allow file-write* (subpath "
        + quote(str(workspace))
        + ') (literal "/dev/null"))'
        + "".join(write_denials)
    )


def run_contained(
    args, workspace: Path, timeout: float, protected_paths: tuple[Path, ...] = ()
):
    """Run this host's Python in an enforced temporary single-process sandbox.

    Arguments must begin with the current host interpreter. Isolated mode is
    inserted even if omitted; a protected supervisor must explicitly add the
    candidate workspace to its own import search when needed. Only declared
    protected external paths are readable, and they remain non-writable.
    Returns CompletedProcess[str]; timeout/output excess raise bounded errors.
    No environment override can import caller credentials or PYTHONPATH.
    """
    if (
        sys.platform != "darwin"
        or not Path("/usr/bin/sandbox-exec").is_file()
        or os.geteuid() == 0
    ):
        raise SandboxUnavailable(
            "Enforced qualification sandbox unavailable on this host; execution refused"
        )
    if (
        not isinstance(args, (tuple, list))
        or not args
        or any(type(a) is not str or "\0" in a for a in args)
    ):
        raise ValueError("An explicit Python argument vector is required")
    if len(args) > 100 or sum(map(len, args)) > 200000:
        raise ValueError("Qualification arguments exceed their bound")
    if (
        type(timeout) not in (int, float)
        or not math.isfinite(timeout)
        or not 0 < timeout <= 3600
    ):
        raise ValueError("A positive bounded qualification timeout is required")
    executable = Path(args[0]).resolve(strict=True)
    if executable != Path(sys.executable).resolve(strict=True):
        raise ValueError("Qualification must use the current host Python interpreter")
    # Apple's CLT /usr/bin/python3 is a launcher shim. Execute the precise
    # framework interpreter instead; the shim may be refused under Seatbelt.
    host_python = str(Path(sys.executable).absolute())
    framework = sysconfig.get_config_var("PYTHONFRAMEWORK")
    if framework and sys.prefix == sys.base_prefix:
        actual = Path(sys.base_prefix) / "Resources/Python.app/Contents/MacOS/Python"
        if actual.is_file():
            executable = actual.resolve(strict=True)
            host_python = str(executable)
    workspace = _workspace(workspace)
    protected = _protected(protected_paths)
    environment = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(workspace),
        "TMPDIR": str(workspace),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "LANG": "en_US.UTF-8",
    }
    # A trusted exec-only launcher sets hard limits without unsafe preexec_fn in
    # a potentially threaded transport host. The same Seatbelt profile applies
    # across exec. No candidate bytes enter this launcher program.
    launcher = (
        "import os,resource,sys;"
        "resource.setrlimit(resource.RLIMIT_CORE,(0,0));"
        "resource.setrlimit(resource.RLIMIT_NPROC,(0,0));"
        f"resource.setrlimit(resource.RLIMIT_CPU,({math.ceil(timeout) + 1},{math.ceil(timeout) + 1}));"
        f"resource.setrlimit(resource.RLIMIT_FSIZE,({MAX_FILE_BYTES},{MAX_FILE_BYTES}));"
        "resource.setrlimit(resource.RLIMIT_NOFILE,(128,128));"
        "os.execv(sys.argv[1],sys.argv[1:])"
    )
    # Preserve the host venv entry path for pyvenv.cfg discovery while the
    # sandbox pins process-exec to its canonical binary and exact tool roots.
    command = [
        "/usr/bin/sandbox-exec",
        "-p",
        _profile(workspace, executable, protected),
        host_python,
        "-I",
        "-B",
        "-c",
        launcher,
        host_python,
        "-I",
        "-B",
        *args[1:],
    ]
    selector = selectors.DefaultSelector()
    try:
        process = subprocess.Popen(
            command,
            cwd=workspace,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            close_fds=True,
        )
    except BaseException:
        selector.close()
        raise
    captured = {"stdout": bytearray(), "stderr": bytearray()}
    deadline = time.monotonic() + timeout
    failure = None

    def stop():
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    try:
        for name, stream in [("stdout", process.stdout), ("stderr", process.stderr)]:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, name)
        while selector.get_map() or process.poll() is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                failure = "timeout"
                break
            for key, _ in selector.select(min(0.05, remaining)):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                room = MAX_OUTPUT_BYTES - len(captured[key.data])
                captured[key.data].extend(chunk[:room])
                if len(chunk) > room:
                    failure = "output"
                    break
            if failure:
                break
    finally:
        # Reap our process and kill its group on every exit path. Fork is denied
        # by Seatbelt; this does not claim protection from an OS sandbox escape.
        try:
            stop()
        finally:
            try:
                process.wait(timeout=2)
            finally:
                selector.close()
                process.stdout.close()
                process.stderr.close()
    stdout, stderr = (
        bytes(captured[name])
        .decode("utf-8", errors="replace")
        .encode("utf-8")[:MAX_OUTPUT_BYTES]
        .decode("utf-8", errors="ignore")
        for name in ("stdout", "stderr")
    )
    if failure == "timeout":
        raise subprocess.TimeoutExpired(
            list(args), timeout, output=stdout, stderr=stderr
        )
    if failure == "output":
        raise OutputLimitExceeded(stdout, stderr)
    if process.returncode != 0 and stderr.startswith("sandbox-exec:"):
        raise SandboxUnavailable(
            "The host refused enforced sandbox setup; no unrestricted retry"
        )
    return subprocess.CompletedProcess(list(args), process.returncode, stdout, stderr)
