"""Contained pytest completion checks for provisional coding observations.

The case interpreter is not an independent attestor: candidate code shares
pytest's memory. These checks reject early exits and incomplete inventories;
export of coding qualification remains blocked until an independent judge exists.
"""
import ast
from collections import Counter
import json
import os
from pathlib import Path
import secrets
import stat
import sys

class UnsafeWorkspace(ValueError):
    pass


def validate_workspace(workspace):
    """Never let a child turn the unsandboxed controller into a file deputy."""
    workspace = Path(workspace)
    if workspace.is_symlink() or not workspace.is_dir():
        raise UnsafeWorkspace("workspace must remain a real directory")
    root_info = workspace.stat()
    if root_info.st_uid != os.getuid() or root_info.st_mode & 0o700 != 0o700:
        raise UnsafeWorkspace("workspace permissions no longer allow safe controller inspection")
    total = 0
    for index, path in enumerate(workspace.rglob("*"), start=1):
        if index > 1000:
            raise UnsafeWorkspace("workspace file inventory exceeds its bound")
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            if info.st_uid != os.getuid() or info.st_mode & 0o700 != 0o700:
                raise UnsafeWorkspace("workspace directory permissions changed")
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise UnsafeWorkspace("workspace contains a symlink, hardlink or special file")
        if info.st_uid != os.getuid() or not info.st_mode & 0o400:
            raise UnsafeWorkspace("workspace file is not safely readable")
        total += info.st_size
        if total > 16 * 1024 * 1024:
            raise UnsafeWorkspace("workspace bytes exceed their bound")


class SuiteResult:
    def __init__(self, code, output, failing, evidence):
        self.returncode, self.output, self.failing, self.evidence = code, output, failing, evidence
        self.complete = evidence.get("completed") is True and evidence.get("inventory_matches") is True

    def __iter__(self):
        return iter((self.returncode, self.output, self.failing))


def frozen_inventory(workspace, test_paths=None):
    """Derive definition identities/cardinalities without importing candidate code.

    Dynamic parametrization is refused instead of guessing a denominator.
    The current frozen corpus uses literal parametrize lists only.
    """
    workspace = Path(workspace)
    paths = test_paths or sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*.py")
                                if p.name.startswith("test_") or p.name.endswith("_test.py"))
    inventory = {}
    for name in paths:
        path = workspace / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(workspace.resolve()):
            raise ValueError("test path must be a regular frozen workspace file")
        tree = ast.parse(path.read_text())
        constants = {node.targets[0].id: node.value for node in tree.body
                     if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}

        def count(function):
            total = 1
            for decorator in function.decorator_list:
                if not isinstance(decorator, ast.Call):
                    continue
                target = decorator.func
                if getattr(target, "attr", getattr(target, "id", "")) != "parametrize":
                    raise ValueError("dynamic test decorator has no frozen cardinality")
                values = decorator.args[1] if len(decorator.args) > 1 else next(
                    (kw.value for kw in decorator.keywords if kw.arg == "argvalues"), None)
                if isinstance(values, ast.Name):
                    values = constants.get(values.id)
                if not isinstance(values, (ast.List, ast.Tuple)) or not values.elts:
                    raise ValueError("parametrized tests need a nonempty literal frozen case list")
                total *= len(values.elts)
            return total

        def visit(nodes, prefix=""):
            for node in nodes:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                    key = name + "::" + prefix + node.name
                    if key in inventory:
                        raise ValueError("duplicate frozen test definition")
                    inventory[key] = count(node)
                elif isinstance(node, ast.ClassDef) and (node.name.startswith("Test") or any(
                        getattr(base, "attr", getattr(base, "id", "")) == "TestCase" for base in node.bases)):
                    visit(node.body, prefix + node.name + "::")
                elif isinstance(node, ast.FunctionDef) and node.name == "pytest_generate_tests":
                    raise ValueError("dynamic collection needs an explicit protected case manifest")
        visit(tree.body)
    if not inventory:
        raise ValueError("frozen acceptance inventory is empty")
    return inventory


def run_suite(workspace, timeout, test_paths=None, expected_inventory=None):
    from qualification_sandbox import run_contained
    validate_workspace(workspace)
    workspace = Path(workspace).resolve()
    inventory = frozen_inventory(workspace, test_paths) if expected_inventory is None else expected_inventory
    if (not isinstance(inventory, dict) or not inventory
            or any(type(key) is not str or "::" not in key for key in inventory)
            or any(type(count) is not int or count <= 0 for count in inventory.values())):
        raise ValueError("expected case inventory must be nonempty with positive cardinalities")
    paths = sorted({key.split("::", 1)[0] for key in inventory})
    if any(Path(name).is_absolute() or ".." in Path(name).parts or not (workspace / name).is_file() for name in paths):
        raise ValueError("expected cases must name regular files inside the workspace")
    nonce = secrets.token_hex(24)
    marker = "QUALIFICATION-COMPLETION:" + nonce + ":"
    tool = Path(__file__).resolve()
    protected = tuple(workspace.rglob("*.py")) + (tool, tool.with_suffix(".ini"))
    process = run_contained([sys.executable, "-I", "-B", str(tool), "--child", str(workspace), nonce, *paths],
                            workspace, timeout, protected_paths=protected)
    validate_workspace(workspace)
    output = process.stdout + process.stderr
    packets = [line[len(marker):] for line in process.stdout.splitlines() if line.startswith(marker)]
    evidence = {"completed": False, "inventory_matches": False, "expected": inventory,
                "process_exit_code": process.returncode, "independent_attestation": False}
    failing = []
    code = process.returncode
    if len(packets) == 1:
        try:
            packet = json.loads(packets[0])
            selected = packet["selected"]
            identities = [item.split("[", 1)[0] for item in selected]
            matches = len(set(selected)) == len(selected) and Counter(identities) == Counter(inventory)
            phases = packet["phases"]
            completed = (packet["session_finished"] is True and packet["exit_code"] == code
                         and not packet["deselected"])
            failing = sorted({node for node, outcomes in phases.items()
                              if any(value.endswith(":failed") for value in outcomes)}
                             | {node for node, outcomes in packet["subtests"].items()
                                if any(value.endswith(":failed") for value in outcomes)}
                             | set(packet["collection_errors"]))
            all_passed = (set(phases) == set(selected) and not packet["collection_errors"]
                          and all(phases[node] == ["setup:passed", "call:passed", "teardown:passed"] for node in selected)
                          and set(packet["subtests"]) <= set(selected)
                          and all(value == "call:passed" for values in packet["subtests"].values() for value in values))
            evidence.update(completed=completed, inventory_matches=matches, all_passed=all_passed, observed=packet)
            if code == 0 and not (completed and matches and all_passed):
                code = -2
        except (ValueError, KeyError, TypeError):
            if code == 0:
                code = -2
    elif code == 0:
        code = -2
    output = "\n".join(line for line in output.splitlines() if not line.startswith(marker))
    if not evidence["completed"]:
        output += "\nVerifier completion was not established.\n"
    return SuiteResult(code, output, failing, evidence)


class CompletionObserver:
    def __init__(self):
        self.selected, self.phases, self.subtests, self.collection_errors, self.deselected = [], {}, {}, [], []
        self.session_finished = False

    def pytest_collection_finish(self, session):
        self.selected = [item.nodeid for item in session.items]

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors.append(report.nodeid)

    def pytest_deselected(self, items):
        self.deselected.extend(item.nodeid for item in items)

    def pytest_runtest_logreport(self, report):
        target = self.subtests if getattr(report, "context", None) is not None else self.phases
        target.setdefault(report.nodeid, []).append(report.when + ":" + report.outcome)

    def pytest_sessionfinish(self, session, exitstatus):
        self.session_finished = True


def child(workspace, nonce, paths):
    import pytest
    # Import the trusted test framework before exposing the candidate workspace.
    sys.path.insert(0, workspace)
    observer = CompletionObserver()
    code = int(pytest.main(["-q", "--no-header", "--noconftest", "--confcutdir", workspace,
                            "--rootdir", workspace, "-p", "no:cacheprovider",
                            "-c", str(Path(__file__).with_suffix(".ini")), *paths], plugins=[observer]))
    packet = {**vars(observer), "exit_code": code}
    print("QUALIFICATION-COMPLETION:" + nonce + ":" + json.dumps(packet, sort_keys=True), flush=True)
    return code


if __name__ == "__main__":
    if len(sys.argv) < 5 or sys.argv[1] != "--child":
        raise SystemExit("internal contained verifier entry point")
    raise SystemExit(child(sys.argv[2], sys.argv[3], sys.argv[4:]))
