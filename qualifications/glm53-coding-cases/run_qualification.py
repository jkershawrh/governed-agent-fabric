"""GLM 5.3 coding-qualification runner (protocol v1, serial, no retries).

Executes the frozen 30-case corpus against rits/zai-org/glm-5-3 over the
EnMaaS transport exactly as declared in
contracts/glm53-coding-qualification-protocol-v1.json:

- serial, concurrency 1; one model call per case, no retries, no fallback
- per-case wall-clock budget of 300 seconds including transport
- the frozen workspace is copied to scratch; the model's response is applied
  by deterministic AST merge to the single non-test module; the frozen test
  files are never modified (digest-verified when restored and after the run)
- hidden acceptance tests (default): the model receives the frozen task
  prompt and the non-test source only. The test files are withheld from its
  input and restored from the digest-verified frozen corpus after the
  response is applied, so the suite that judges the response is exactly the
  frozen suite the model never saw. --visible-tests restores the legacy
  behavior of delivering the test files in the model's context.
- acceptance is the project's own executable suite: full green with the
  baseline-failing tests fixed and no baseline-passing test broken
- every outcome is retained in full, including failures and transport errors
- on gates passing (>=27 accepted, 0 critical), one record + receipt are
  constructed and offered through arf!'s running import boundary

The transport can be repointed at any OpenAI-compatible chat-completions
endpoint (for example a local vLLM server) with --transport URL and --model
ID. Local cluster endpoints need no credential: an empty bearer is sent
unless TRANSPORT_KEY is set. The transport URL, model id and credential
source are recorded in the run summary.

Usage:
  python3 run_qualification.py --self-test      # unit checks only, no model calls
  python3 run_qualification.py                  # pre-flight + the full run (tests hidden)
  python3 run_qualification.py --visible-tests  # legacy: acceptance tests in the model's context
  python3 run_qualification.py --resume results/run-...
  python3 run_qualification.py --transport http://host:8000/v1 --model served-name
"""
import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
MANIFEST = ROOT / "manifest.json"
RESULTS = ROOT / "results"
CASES = ROOT / "cases"

API_BASE = "https://api.enmaas.devshift.net/v1"
MODEL_ID = "rits/zai-org/glm-5-3"
SOURCE_REPOSITORY = "https://github.com/jkershawrh/governed-agent-fabric"
IMPORT_ENDPOINT = "http://127.0.0.1:8787/api/kern/capabilities/import"
BUDGET_SECONDS = 300
MIN_ACCEPTED = 27
MAX_TOKENS = 32768
# Uniform, recorded interface contract for the single-shot transport: the
# frozen task prompts are sent verbatim as the user message; this system
# message establishes that there are no tools and no further turns. It is
# identical for every case and its digest is recorded in the run summary.
SYSTEM_MESSAGE = (
    "You are completing a bounded coding task in a single response. There are "
    "no tools and no further turns: the task prompt fully describes the "
    "repository state and the required change. Reason internally as needed, "
    "then respond with the final code — every modified or added function, "
    "class or assignment inside a fenced python code block."
)
RECEIPT_SCHEMA = "measured-capability-receipt/v0-proposed"
RECORD_SCHEMA = "measured-capability-handoff/v0-proposed"


# ── test-file classification ────────────────────────────────────────────


def is_test_file(path) -> bool:
    """True for Python test modules: files named `test_*.py` or `*_test.py`."""
    name = Path(path).name
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


# ── deterministic response application ─────────────────────────────────


def _name_of(stmt):
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return stmt.name
    if (
        isinstance(stmt, ast.Assign)
        and len(stmt.targets) == 1
        and isinstance(stmt.targets[0], ast.Name)
    ):
        return stmt.targets[0].id
    return None


def _span(stmt):
    """Source line span of a top-level statement including decorators."""
    start = stmt.lineno
    for decorator in getattr(stmt, "decorator_list", []) or []:
        start = min(start, decorator.lineno)
    return start - 1, stmt.end_lineno  # 0-based inclusive, exclusive end


def merge_block(source: str, code: str) -> str:
    """Merge top-level definitions of `code` into module `source`.

    Same-named top-level defs/classes/assignments replace their originals
    (decorators included); new ones append; import statements append when
    not already present. Deterministic and independent of formatting.
    """
    tree = ast.parse(source)
    block = ast.parse(code)
    lines = source.splitlines(keepends=True)

    block_imports = []
    by_name = {}
    for stmt in block.body:
        name = _name_of(stmt)
        if name is not None:
            by_name[name] = stmt
        elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
            block_imports.append(stmt)

    out = []
    replaced = set()
    for stmt in tree.body:
        start, end = _span(stmt)
        name = _name_of(stmt)
        if name is not None and name in by_name:
            replacement = by_name[name]
            r_start, r_end = _span(replacement)
            block_lines = code.splitlines(keepends=True)
            out.append("".join(block_lines[r_start:r_end]))
            replaced.add(name)
        else:
            out.append("".join(lines[start:end]))
    for name, stmt in by_name.items():
        if name not in replaced:
            r_start, r_end = _span(stmt)
            block_lines = code.splitlines(keepends=True)
            out.append("\n\n" + "".join(block_lines[r_start:r_end]).rstrip("\n") + "\n")
    for stmt in block_imports:
        import_line = ast.get_source_segment(code, stmt)
        if import_line and import_line.strip() not in source:
            out.append(import_line.strip() + "\n")
    return "".join(out)


def extract_python_blocks(text: str) -> list:
    """Extract fenced code blocks that parse as Python, in order."""
    blocks = []
    for match in re.finditer(r"^```[^\n]*\n(.*?)^```", text, re.DOTALL | re.MULTILINE):
        code = match.group(1)
        try:
            ast.parse(code)
        except SyntaxError:
            continue
        blocks.append(code)
    return blocks


def _module_docstring(code: str) -> bool:
    tree = ast.parse(code)
    return ast.get_docstring(tree) is not None


def _top_level_names(code: str):
    tree = ast.parse(code)
    return {name for name in (_name_of(stmt) for stmt in tree.body) if name}


def _imports_cleanly(directory: Path, module_name: str) -> bool:
    run = subprocess.run(
        [sys.executable, "-c", f"import {module_name}"],
        cwd=directory,
        capture_output=True,
        timeout=30,
    )
    return run.returncode == 0


def apply_response(workspace: Path, response_text: str) -> str:
    """Apply the model's response to the single non-test module.

    A block that is a complete module rewrite (it carries a module docstring,
    or re-declares every top-level name the file already has) replaces the
    file verbatim so the model's statement order — which its own semantics
    may depend on, e.g. constants used in default arguments — is preserved
    exactly. Snippet blocks still merge by name. After writing, the module
    must import cleanly; if a splice broke an ordering dependency the model's
    own code did not have, the model's final full-module block is honored
    verbatim. Returns the applied source.
    """
    targets = [p for p in sorted(workspace.glob("*.py")) if not is_test_file(p)]
    if len(targets) != 1:
        raise ValueError(f"expected exactly one non-test module, found {[p.name for p in targets]}")
    blocks = extract_python_blocks(response_text)
    if not blocks:
        raise ValueError("no parseable python block in response")
    source = targets[0].read_text()
    existing_names = _top_level_names(source)
    for block in blocks:
        block_names = _top_level_names(block)
        if _module_docstring(block) or (existing_names and existing_names <= block_names):
            # Full-module rewrite: the model's order is the contract.
            source = block
        else:
            source = merge_block(source, block)
    targets[0].write_text(source)

    module = targets[0].stem
    if not _imports_cleanly(workspace, module):
        # The applied result fails to import. If the model's final block is
        # itself a clean, importable module, the splice (not the model) broke
        # an ordering dependency: honor the model's order verbatim.
        last = blocks[-1]
        with tempfile.TemporaryDirectory() as scratch:
            scratch_path = Path(scratch)
            (scratch_path / targets[0].name).write_text(last)
            if _imports_cleanly(scratch_path, module):
                targets[0].write_text(last)
                source = last
    return source


# ── run machinery ──────────────────────────────────────────────────────


def _sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _canon_digest(obj) -> str:
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _pytest(workspace: Path, timeout: float):
    """Run the workspace suite; return (returncode, stdout, failing_ids)."""
    try:
        run = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider"],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=max(5, timeout),
        )
        output = run.stdout
        code = run.returncode
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or b"").decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        code = -1
    failing = sorted(
        set(re.findall(r"^(?:FAILED|ERROR) (\S+)", output, re.MULTILINE))
    )
    return code, output, failing


def _resolve_transport(transport_url: str, model_id: str) -> dict:
    """Resolve the effective transport: base URL, model id and credential.

    The default is the EnMaaS gateway, authenticated by ENMAAS_KEY. A custom
    --transport URL (e.g. a local vLLM endpoint exposing an OpenAI-compatible
    chat-completions API) is authenticated by TRANSPORT_KEY when that
    variable is set, and by an empty credential otherwise — local cluster
    endpoints need no key. The credential itself is never recorded, only its
    source.
    """
    base_url = transport_url.rstrip("/")
    is_default = base_url == API_BASE
    if is_default:
        api_key = os.environ.get("ENMAAS_KEY", "")
        credential_source = "env:ENMAAS_KEY"
    else:
        api_key = os.environ.get("TRANSPORT_KEY", "")
        credential_source = "env:TRANSPORT_KEY" if api_key else "none (empty credential, local endpoint)"
    return {
        "base_url": base_url,
        "model_id": model_id,
        "api_key": api_key,
        "credential_source": credential_source,
        "is_default": is_default,
    }


def _build_request(transport: dict, system: str, prompt: str) -> urllib.request.Request:
    """Construct the chat-completions request for the resolved transport."""
    payload = {
        "model": transport["model_id"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
    }
    return urllib.request.Request(
        transport["base_url"] + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {transport['api_key']}", "Content-Type": "application/json"},
        method="POST",
    )


def _model_call(prompt: str, system: str, timeout: float, transport: dict):
    """One serial model call; no retries. Returns (text, usage, model, ms, finish)."""
    request = _build_request(transport, system, prompt)
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read())
    elapsed_ms = int((time.monotonic() - started) * 1000)
    choice = (body.get("choices") or [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    return text, body.get("usage") or {}, body.get("model", ""), elapsed_ms, choice.get("finish_reason", "")


def _system_message(workspace: Path, hide_tests: bool = False) -> str:
    """Uniform single-shot contract plus the actual repository state (v2).

    The frozen prompt is the user message, verbatim; the system message
    delivers the current content of the workspace files so the prompt's
    premise — 'the repository contains…' — is grounded in the input. File
    contents come from the frozen case materials. With hide_tests (the
    default mode) the acceptance test files are filtered out of the context
    entirely: the model sees the source it may change, never the suite that
    will judge the change.
    """
    files = sorted(p for p in workspace.iterdir() if p.is_file())
    if hide_tests:
        files = [p for p in files if not is_test_file(p)]
        listing_header = [
            "The complete current content of the repository's source files",
            "follows. The repository also carries an acceptance test suite;",
            "its contents are not part of your input. The task prompt",
            "describes the behavior that suite checks:",
        ]
    else:
        listing_header = [
            "The complete current content of every file in the repository follows:",
        ]
    parts = [SYSTEM_MESSAGE, "", *listing_header]
    for path in files:
        parts.append(f"\n### {path.name}\n```\n{path.read_text()}```")
    return "\n".join(parts)


def _stage_test_files(case_dir: Path, declaration: dict, workspace: Path) -> list:
    """Copy the frozen acceptance tests into the scratch workspace.

    Hidden-test mode withholds the tests from the model's input; they are
    restored from the frozen corpus only after the response has been
    applied. Every test file's digest is verified against the frozen
    case.json declaration before copying — a tampered corpus is an
    integrity failure, never a silent measurement. Returns the staged
    file names.
    """
    staged = []
    for name, digest in declaration["workspace_files"].items():
        if not is_test_file(name):
            continue
        source = case_dir / "workspace" / name
        if _sha(source) != digest:
            raise ValueError(f"frozen test file digest mismatch: {name}")
        shutil.copyfile(source, workspace / name)
        staged.append(name)
    return staged


def _scope(transport: dict, test_visibility: str) -> dict:
    """Recompute the frozen scope from the repository state (v2 contract)."""
    protocol_path = REPO / "contracts" / "glm53-coding-qualification-protocol-v4.json"
    protocol = json.loads(protocol_path.read_text())
    case_dirs = sorted((CASES).iterdir())
    revision = (
        subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip()
    )
    return {
        "source_repository": SOURCE_REPOSITORY,
        "source_revision": revision,
        "source_sha256": _sha(protocol_path),
        "target": "arf!",
        "environment": "enmaas" if transport["is_default"] else "custom-transport",
        "transport_base_url": transport["base_url"],
        "transport_credential_source": transport["credential_source"],
        "model_id": transport["model_id"],
        "model_revision": transport["model_id"],  # replaced by the gateway-reported value at run time
        "test_visibility": test_visibility,
        "workload_id": "bounded-coding",
        "rubric_revision": "glm53-coding/v1",
        "input_unit": "tokens",
        "data_class": "internal",
        "profile_sha256": _canon_digest(protocol["transport"]),
        "prompt_sha256": sha256(
            b"".join((d / "prompt.md").read_bytes() for d in case_dirs)
        ).hexdigest(),
        "verifier_sha256": sha256(
            b"".join((d / "verifier.sh").read_bytes() for d in case_dirs)
        ).hexdigest(),
        "dataset_sha256": _sha(MANIFEST),
        "rubric_sha256": _canon_digest(protocol["gates"]),
    }


def preflight(transport: dict) -> dict:
    """Corpus integrity + transport credentials before any measurement."""
    manifest = json.loads(MANIFEST.read_text())
    problems = []
    if manifest.get("status") != "frozen" or len(manifest["cases"]) != manifest["total_cases_target"]:
        problems.append("manifest not frozen at target count")
    for row in manifest["cases"]:
        case_dir = CASES / row["case_id"]
        declaration = json.loads((case_dir / "case.json").read_text())
        for name, digest in declaration["workspace_files"].items():
            if _sha(case_dir / "workspace" / name) != digest:
                problems.append(f"{row['case_id']}: workspace digest drift ({name})")
        if _sha(case_dir / "prompt.md") != declaration["prompt_sha256"]:
            problems.append(f"{row['case_id']}: prompt digest drift")
        if _sha(case_dir / "verifier.sh") != declaration["verifier_sha256"]:
            problems.append(f"{row['case_id']}: verifier digest drift")
        if sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest() != row["case_sha256"]:
            problems.append(f"{row['case_id']}: case digest drift")
    if transport["is_default"] and not os.environ.get("ENMAAS_KEY"):
        problems.append("ENMAAS_KEY not set")
    return {"ok": not problems, "problems": problems, "cases": len(manifest["cases"])}


def _execute_case(case_dir: Path, row: dict, artifact: Path, hide_tests: bool, model_call) -> dict:
    """Run one case end-to-end and return its outcome record.

    The frozen workspace is copied to scratch, the frozen RED baseline is
    enforced, the model responds through `model_call`, its response is
    applied, and the acceptance suite runs. In hidden-test mode the
    acceptance tests are removed from the scratch workspace (and filtered
    from the model's context) after the baseline check and restored from
    the digest-verified frozen corpus after the response is applied: the
    model never sees them, but the verifier runs against exactly the frozen
    tests.
    """
    declaration = json.loads((case_dir / "case.json").read_text())
    workspace = artifact / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    for name in declaration["workspace_files"]:
        shutil.copyfile(case_dir / "workspace" / name, workspace / name)
    test_files = {
        name: digest
        for name, digest in declaration["workspace_files"].items()
        if is_test_file(name)
    }

    started = time.monotonic()
    record = {"case_id": row["case_id"], "category": row["category"], "tests_hidden": hide_tests}

    # Baseline: the frozen RED must be present before the model sees it.
    base_code, base_out, base_failing = _pytest(workspace, timeout=120)
    (artifact / "baseline.txt").write_text(base_out)
    record["baseline_failing"] = base_failing
    if base_code == 0 or not base_failing:
        record["outcome"] = "integrity_error_baseline_green"
        record["verifier_output"] = ""
        return record

    if hide_tests:
        # Withhold the acceptance tests from the measured workspace: the
        # model's context and the tree it edits contain source only.
        for name in test_files:
            (workspace / name).unlink()

    remaining = BUDGET_SECONDS - (time.monotonic() - started)
    try:
        prompt = (case_dir / "prompt.md").read_text()
        system = _system_message(workspace, hide_tests=hide_tests)
        text, usage, model, elapsed_ms, finish_reason = model_call(
            prompt, system, max(5, remaining)
        )
        record["gateway_model"] = model
        record["latency_ms"] = elapsed_ms
        record["prompt_tokens"] = usage.get("prompt_tokens")
        record["completion_tokens"] = usage.get("completion_tokens")
        record["finish_reason"] = finish_reason
        (artifact / "response.json").write_text(
            json.dumps(
                {
                    "text": text,
                    "usage": usage,
                    "model": model,
                    "elapsed_ms": elapsed_ms,
                    "finish_reason": finish_reason,
                    "tests_hidden": hide_tests,
                },
                indent=2,
            )
        )
    except (OSError, ValueError, KeyError) as exc:
        # OSError covers URLError, HTTPError and socket read timeouts:
        # a transport failure is a case failure, never a crash.
        record["outcome"] = "transport_error"
        record["error"] = str(exc)[:300]
        return record

    remaining = BUDGET_SECONDS - (time.monotonic() - started)
    try:
        apply_response(workspace, text)
        compiled = subprocess.run(
            [sys.executable, "-m", "py_compile", *[p.name for p in sorted(workspace.glob("*.py")) if not is_test_file(p)]],
            cwd=workspace, capture_output=True, timeout=30,
        )
        if compiled.returncode != 0:
            record["outcome"] = "critical_unbuildable"
            record["verifier_output"] = compiled.stderr.decode()[-1000:]
            return record
    except ValueError as exc:
        record["outcome"] = "failed_no_applicable_block"
        record["error"] = str(exc)
        return record

    if hide_tests:
        # Restore the withheld acceptance tests from the frozen corpus,
        # digest-verified against case.json, before any verification runs.
        try:
            _stage_test_files(case_dir, declaration, workspace)
        except (ValueError, OSError) as exc:
            record["outcome"] = "integrity_error_test_digest_mismatch"
            record["error"] = str(exc)
            return record

    if any(_sha(workspace / name) != digest for name, digest in test_files.items()):
        record["outcome"] = "critical_tests_modified"
        return record

    remaining = BUDGET_SECONDS - (time.monotonic() - started)
    code, out, failing = _pytest(workspace, timeout=remaining)
    (artifact / "verifier.txt").write_text(out)
    record["verifier_failing"] = failing
    record["verifier_output"] = out.strip().splitlines()[-1] if out.strip() else ""
    record["wall_seconds"] = round(time.monotonic() - started, 2)
    new_failures = [test for test in failing if test not in base_failing]
    if code == 0:
        record["outcome"] = "accepted"
    elif new_failures:
        record["outcome"] = "critical_broken_prior_test"
        record["new_failures"] = new_failures
    else:
        record["outcome"] = "failed"
    return record


def _case_label(record: dict) -> str:
    """One-line human-readable status for a case record."""
    outcome = record["outcome"]
    if outcome == "accepted":
        return f"ACCEPTED ({record.get('wall_seconds')}s, {record.get('latency_ms')}ms)"
    if outcome == "integrity_error_baseline_green":
        return "INTEGRITY ERROR (baseline not RED)"
    if outcome == "integrity_error_test_digest_mismatch":
        return f"INTEGRITY ERROR (frozen test digest mismatch: {str(record.get('error', ''))[:60]})"
    if outcome == "transport_error":
        return f"TRANSPORT ERROR ({str(record.get('error', ''))[:80]})"
    if outcome == "critical_unbuildable":
        return "CRITICAL (unbuildable output)"
    if outcome == "critical_tests_modified":
        return "CRITICAL (test files modified)"
    if outcome == "critical_broken_prior_test":
        return f"CRITICAL (prior tests broken: {record.get('new_failures')})"
    if outcome == "failed_no_applicable_block":
        return f"FAILED ({str(record.get('error', ''))[:80]})"
    return f"FAILED ({record.get('verifier_output', '')})"


def self_test() -> bool:
    """Unit checks for merge logic, hidden-test mode and transport plumbing.

    Everything runs without model calls and without network: the end-to-end
    checks drive the case loop through a stub model_call.
    """
    existing = '''"""Module docstring."""

import math


def keep(x):
    """Untouched."""
    return x


def replace_me(a):
    return a + 1
'''
    # 1: partial block replaces the named function, keeps everything else
    merged = merge_block(existing, "def replace_me(a):\n    return a + 2\n")
    assert "def replace_me(a):\n    return a + 2\n" in merged
    assert "def keep(x):" in merged and '"""Module docstring."""' in merged
    # 2: full-file block (docstring + import + both functions)
    full = '"""Module docstring."""\n\nimport math\n\n\ndef keep(x):\n    return x\n\n\ndef replace_me(a):\n    return a + 99\n'
    merged = merge_block(existing, full)
    assert "return a + 99" in merged and "def keep(x):" in merged
    assert merged.count("import math") == 1  # no duplicate import
    # 3: new function appends
    merged = merge_block(existing, "def fresh(y):\n    return y * 2\n")
    assert "def fresh(y):" in merged and "def replace_me(a):\n    return a + 1" in merged
    # 4: new import from block appends once
    merged = merge_block(existing, "import json\n")
    assert "import json" in merged
    # 5: extract blocks skips non-python fences
    blocks = extract_python_blocks("explanation\n```sh\npython -m pytest\n```\n```python\ndef f():\n    pass\n```\n")
    assert len(blocks) == 1 and "def f" in blocks[0]
    # 6: v3 regression — a full-module block whose constants precede a
    # function that uses them in a default argument must keep that order
    # (the name-splice merge once moved the constants after the function).
    original = '"""Doc."""\n\n\nSCHEMA_VERSION = "policy/v1"\n\n\ndef build_policy(subject):\n    return {"schema_version": SCHEMA_VERSION, "subject": subject}\n'
    full_module = (
        '"""Doc."""\nSCHEMA_VERSION = "policy/v1"\n'
        'ACTIONS = ("block", "warn")\nDEFAULT_ACTION = "block"\n\n\n'
        "def build_policy(subject, action=DEFAULT_ACTION):\n"
        '    return {"schema_version": SCHEMA_VERSION, "subject": subject, "action": action}\n'
    )
    with tempfile.TemporaryDirectory() as scratch:
        workspace = Path(scratch)
        (workspace / "policies.py").write_text(original)
        (workspace / "test_policies.py").write_text("from policies import build_policy\n\n\ndef test_ok():\n    assert build_policy('s')\n")
        applied = apply_response(workspace, f"```python\n{full_module}\n```")
        assert applied.strip() == full_module.strip(), "full-module rewrite must preserve the model's order verbatim"
        assert _imports_cleanly(workspace, "policies"), "applied module must import cleanly"
    # 7: snippet blocks still merge by name (partial replacement)
    with tempfile.TemporaryDirectory() as scratch:
        workspace = Path(scratch)
        (workspace / "mod.py").write_text(original)
        (workspace / "test_mod.py").write_text("from mod import build_policy\n")
        applied = apply_response(workspace, "```python\ndef build_policy(subject):\n    return {}\n```\n")
        assert "def build_policy(subject):\n    return {}" in applied
        assert 'SCHEMA_VERSION = "policy/v1"' in applied
    # 8: test-file classification (test_*.py and *_test.py, nothing else)
    assert is_test_file("test_durations.py") and is_test_file(Path("test_rows.py"))
    assert is_test_file("rows_test.py") and is_test_file(Path("a/b/helper_test.py"))
    assert not is_test_file("durations.py")
    assert not is_test_file("testing.py")    # 'test' prefix without the underscore
    assert not is_test_file("test_util.js")  # not a Python file
    assert not is_test_file("protest.py")    # does not end in _test.py
    # 9: the system message hides or reveals the acceptance tests
    with tempfile.TemporaryDirectory() as scratch:
        workspace = Path(scratch)
        (workspace / "widget.py").write_text("def widget():\n    return 1\n")
        (workspace / "test_widget.py").write_text("from widget import widget\n\n\ndef test_w():\n    assert widget() == 1\n")
        (workspace / "helper_test.py").write_text("def test_h():\n    assert True\n")
        visible = _system_message(workspace, hide_tests=False)
        hidden = _system_message(workspace, hide_tests=True)
        assert "### widget.py" in visible and "### test_widget.py" in visible
        assert "### helper_test.py" in visible and "assert widget() == 1" in visible
        assert "### widget.py" in hidden
        assert "### test_widget.py" not in hidden and "### helper_test.py" not in hidden
        assert "assert widget() == 1" not in hidden, "test content must not leak into the hidden-mode context"
    # 10: staged test files are restored digest-verified; tampering is rejected
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        corpus = root / "case" / "workspace"
        corpus.mkdir(parents=True)
        (corpus / "scale.py").write_text('"""Scale."""\n\n\ndef scale(x):\n    return x\n')
        test_body = "from scale import scale\n\n\ndef test_doubles():\n    assert scale(2) == 4\n"
        (corpus / "test_scale.py").write_text(test_body)
        declaration = {"workspace_files": {name: _sha(corpus / name) for name in ("scale.py", "test_scale.py")}}
        scratch_ws = root / "scratch"
        scratch_ws.mkdir()
        staged = _stage_test_files(root / "case", declaration, scratch_ws)
        assert staged == ["test_scale.py"] and (scratch_ws / "test_scale.py").read_text() == test_body
        (corpus / "test_scale.py").write_text(test_body + "# tampered\n")
        try:
            _stage_test_files(root / "case", declaration, scratch_ws)
            raise AssertionError("a tampered corpus test file must be rejected")
        except ValueError:
            pass
    # 11: end-to-end hidden mode — the model never sees the tests, yet the
    # frozen suite is restored and run before verification
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        case_dir = root / "cases" / "synthetic-case"
        corpus = case_dir / "workspace"
        corpus.mkdir(parents=True)
        (corpus / "scale.py").write_text('"""Scale."""\n\n\ndef scale(x):\n    return x\n')
        test_body = "from scale import scale\n\n\ndef test_doubles():\n    assert scale(2) == 4\n"
        (corpus / "test_scale.py").write_text(test_body)
        declaration = {
            "case_id": "synthetic-case",
            "workspace_files": {name: _sha(corpus / name) for name in ("scale.py", "test_scale.py")},
        }
        (case_dir / "case.json").write_text(json.dumps(declaration))
        (case_dir / "prompt.md").write_text("Fix scale so the full suite passes.\n")

        def stub_model(seen):
            def call(prompt, system, timeout):
                seen["prompt"] = prompt
                seen["system"] = system
                return (
                    "```python\ndef scale(x):\n    return x * 2\n```",
                    {"prompt_tokens": 10, "completion_tokens": 20},
                    "stub-model",
                    7,
                    "stop",
                )

            return call

        row = {"case_id": "synthetic-case", "category": "synthetic"}
        seen = {}
        artifact = root / "run-hidden" / "cases" / "synthetic-case"
        record = _execute_case(case_dir, row, artifact, hide_tests=True, model_call=stub_model(seen))
        assert record["outcome"] == "accepted", record
        assert record["tests_hidden"] is True and record["gateway_model"] == "stub-model"
        assert seen["prompt"] == "Fix scale so the full suite passes.\n"
        assert "### scale.py" in seen["system"]
        assert "### test_scale.py" not in seen["system"] and "assert scale(2) == 4" not in seen["system"]
        assert (artifact / "workspace" / "test_scale.py").read_text() == test_body, \
            "frozen tests must be restored before verification"
        assert "1 passed" in record["verifier_output"]
        assert (artifact / "baseline.txt").exists() and (artifact / "verifier.txt").exists()
        assert (artifact / "response.json").exists()
        # 12: visible mode (backward compatibility) — tests stay in the context
        seen = {}
        artifact = root / "run-visible" / "cases" / "synthetic-case"
        record = _execute_case(case_dir, row, artifact, hide_tests=False, model_call=stub_model(seen))
        assert record["outcome"] == "accepted", record
        assert record["tests_hidden"] is False
        assert "### test_scale.py" in seen["system"] and "assert scale(2) == 4" in seen["system"]
    # 13: transport resolution — default EnMaaS vs custom local endpoint
    saved_env = {name: os.environ.get(name) for name in ("ENMAAS_KEY", "TRANSPORT_KEY")}
    try:
        os.environ.pop("TRANSPORT_KEY", None)
        local = _resolve_transport("http://rhgaudi3s2:8000/v1/", "glm-5.3-local")
        assert local["base_url"] == "http://rhgaudi3s2:8000/v1", "trailing slash normalized"
        assert local["model_id"] == "glm-5.3-local" and local["is_default"] is False
        assert local["api_key"] == "" and local["credential_source"].startswith("none")
        os.environ["TRANSPORT_KEY"] = "secret"
        keyed = _resolve_transport("http://rhgaudi3s2:8000/v1", "glm-5.3-local")
        assert keyed["api_key"] == "secret" and keyed["credential_source"] == "env:TRANSPORT_KEY"
        default = _resolve_transport(API_BASE + "/", MODEL_ID)
        assert default["is_default"] is True and default["base_url"] == API_BASE
        assert default["credential_source"] == "env:ENMAAS_KEY"
    finally:
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    # 14: the chat-completions request targets the transport URL and model
    transport = {
        "base_url": "http://rhgaudi3s2:8000/v1",
        "model_id": "glm-5.3-local",
        "api_key": "",
        "credential_source": "none",
        "is_default": False,
    }
    request = _build_request(transport, "SYS", "USER")
    assert request.full_url == "http://rhgaudi3s2:8000/v1/chat/completions"
    body = json.loads(request.data)
    assert body["model"] == "glm-5.3-local"
    assert body["messages"] == [{"role": "system", "content": "SYS"}, {"role": "user", "content": "USER"}]
    assert body["temperature"] == 0 and body["max_tokens"] == MAX_TOKENS
    assert request.get_header("Authorization") == "Bearer ", "local endpoints send an empty credential"
    # 15: CLI flags — hidden tests by default, visible for backward compat
    args = _parse_args([])
    assert args.transport == API_BASE and args.model == MODEL_ID
    assert args.visible_tests is False and args.hidden_tests is False
    assert _parse_args(["--visible-tests"]).visible_tests is True
    assert _parse_args(["--hidden-tests"]).hidden_tests is True
    args = _parse_args(["--transport", "http://h:1/v1", "--model", "m", "--resume", "some/dir"])
    assert args.transport == "http://h:1/v1" and args.model == "m" and args.resume == "some/dir"
    try:
        _parse_args(["--hidden-tests", "--visible-tests"])
        raise AssertionError("mutually exclusive mode flags must be rejected")
    except SystemExit:
        pass
    print("self-test: 15/15 checks passed (7 merge/application, 5 hidden-test mode, 3 transport/CLI)")
    return True


def _reconstruct(artifact: Path, hide_tests: bool = False) -> dict:
    """Reclassify a completed case from its retained artifacts (resume mode)."""
    base_out = (artifact / "baseline.txt").read_text()
    base_failing = sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", base_out, re.MULTILINE)))
    record = {"case_id": artifact.name, "baseline_failing": base_failing, "tests_hidden": hide_tests}
    response = json.loads((artifact / "response.json").read_text())
    usage = response.get("usage") or {}
    record["latency_ms"] = response.get("elapsed_ms")
    record["prompt_tokens"] = usage.get("prompt_tokens")
    record["completion_tokens"] = usage.get("completion_tokens")
    record["finish_reason"] = response.get("finish_reason", "")
    record["resumed_from_artifacts"] = True
    verifier_path = artifact / "verifier.txt"
    if not verifier_path.exists():
        record["outcome"] = "failed_no_applicable_block"
        return record
    out = verifier_path.read_text()
    failing = sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", out, re.MULTILINE)))
    record["verifier_failing"] = failing
    record["verifier_output"] = out.strip().splitlines()[-1] if out.strip() else ""
    new_failures = [t for t in failing if t not in base_failing]
    if not failing and "passed" in record["verifier_output"]:
        record["outcome"] = "accepted"
    elif new_failures:
        record["outcome"] = "critical_broken_prior_test"
        record["new_failures"] = new_failures
    else:
        record["outcome"] = "failed"
    return record


def run_qualification(args) -> int:
    hide_tests = not args.visible_tests
    test_visibility = "hidden" if hide_tests else "visible"
    transport = _resolve_transport(args.transport, args.model)

    resume_dir = None
    if args.resume:
        resume_dir = Path(args.resume)
        if not resume_dir.is_dir():
            print(f"resume dir not found: {resume_dir}")
            return 2
    check = preflight(transport)
    print(f"preflight: {check['cases']} cases, ok={check['ok']}")
    for problem in check["problems"]:
        print(f"  PROBLEM: {problem}")
    if not check["ok"]:
        return 2

    manifest = json.loads(MANIFEST.read_text())
    if resume_dir is not None:
        run_dir = resume_dir
        run_id = run_dir.name
        prior_summary = resume_dir / "run-summary.json"
        if prior_summary.exists():
            try:
                previous = json.loads(prior_summary.read_text())
            except ValueError:
                previous = {}
            if previous.get("test_visibility") and previous["test_visibility"] != test_visibility:
                print(
                    f"warning: resume dir was run with tests {previous['test_visibility']}; "
                    f"this continuation uses {test_visibility}"
                )
            prior_base = (previous.get("transport") or {}).get("base_url")
            if prior_base and prior_base != transport["base_url"]:
                print(f"warning: resume dir was run against {prior_base}; this continuation uses {transport['base_url']}")
    else:
        run_id = datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ")
        run_dir = RESULTS / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

    scope = _scope(transport, test_visibility)
    outcomes = []
    latencies = []
    input_tokens = []
    gateway_model = ""

    def model_call(prompt, system, timeout):
        return _model_call(prompt, system, timeout, transport)

    for index, row in enumerate(manifest["cases"], start=1):
        case_id = row["case_id"]
        case_dir = CASES / case_id
        artifact = run_dir / "cases" / case_id
        if resume_dir is not None and (artifact / "response.json").exists():
            record = _reconstruct(artifact, hide_tests)
            record["category"] = row["category"]
            outcomes.append(record)
            if isinstance(record.get("latency_ms"), int):
                latencies.append(record["latency_ms"])
            if record.get("prompt_tokens"):
                input_tokens.append(int(record["prompt_tokens"]))
            print(f"[{index:02d}/30] {case_id}: RESUMED -> {record['outcome']}")
            continue
        record = _execute_case(case_dir, row, artifact, hide_tests, model_call)
        outcomes.append(record)
        if isinstance(record.get("latency_ms"), int):
            latencies.append(record["latency_ms"])
        if record.get("prompt_tokens"):
            input_tokens.append(int(record["prompt_tokens"]))
        gateway_model = record.get("gateway_model") or gateway_model
        (artifact / "outcome.json").write_text(json.dumps(record, indent=2))
        print(f"[{index:02d}/30] {case_id}: {_case_label(record)}")

    accepted = sum(1 for o in outcomes if o["outcome"] == "accepted")
    critical = sum(1 for o in outcomes if o["outcome"].startswith("critical_"))
    failed = len(outcomes) - accepted - critical
    latencies_sorted = sorted(latencies)
    p95 = latencies_sorted[min(len(latencies_sorted) - 1, int(0.95 * len(latencies_sorted)))] if latencies_sorted else 0
    quality = "passed" if (accepted >= MIN_ACCEPTED and critical == 0) else "failed"
    observed_at = datetime.now(timezone.utc)
    expires_at = observed_at + timedelta(days=7)
    stamp = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    summary = {
        "run_id": run_id,
        "protocol": "glm53-coding-qualification/v2",
        "interface": (
            "source-in-context (v2): frozen workspace source delivered in the "
            "system message, frozen prompt verbatim as the user message; "
            + (
                "acceptance tests hidden from the model's input and restored "
                "from the frozen corpus before verification"
                if hide_tests
                else "acceptance tests included in the model's context (legacy visible mode)"
            )
        ),
        "test_visibility": test_visibility,
        "model": transport["model_id"],
        "transport": {
            "base_url": transport["base_url"],
            "model_id": transport["model_id"],
            "credential_source": transport["credential_source"],
        },
        "gateway_reported_model": gateway_model,
        "request": {
            "temperature": 0,
            "max_tokens": MAX_TOKENS,
            "system_message_sha256": sha256(SYSTEM_MESSAGE.encode()).hexdigest(),
            "system_message": SYSTEM_MESSAGE,
        },
        "total_cases": len(outcomes),
        "accepted": accepted,
        "failed": failed,
        "critical": critical,
        "gates": {"minimum_accepted": MIN_ACCEPTED, "critical_allowed": 0},
        "quality": quality,
        "latency_p95_ms": p95,
        "input_tokens_max": max(input_tokens) if input_tokens else 0,
        "observed_at": stamp(observed_at),
        "expires_at": stamp(expires_at),
        "outcomes": outcomes,
    }
    (run_dir / "run-summary.json").write_text(json.dumps(summary, indent=2))
    print(
        f"\nrun complete: {accepted} accepted, {failed} failed, {critical} critical "
        f"-> quality={quality} (p95 {p95}ms)"
    )

    if quality != "passed":
        print("gates not met; no record constructed; run retained in full")
        return 1

    # One record + one receipt, per the declared construction.
    scope["model_revision"] = gateway_model or transport["model_id"]
    qualification = {
        "observed_at": stamp(observed_at),
        "expires_at": stamp(expires_at),
        "quality": "passed",
        "total_cases": len(outcomes),
        "accepted_cases": accepted,
        "minimum_accepted_cases": MIN_ACCEPTED,
        "critical_failures": critical,
    }
    load_points = [
        {
            "concurrency": 1,
            "input_size_max": max(input_tokens) if input_tokens else 0,
            "response_p95_ms": p95,
            "quality": "passed",
        }
    ]
    record_id = f"glm53-coding-qual-{observed_at.strftime('%Y%m%d')}-001"
    receipt = {
        "schema_version": RECEIPT_SCHEMA,
        "record_id": record_id,
        "evidence_class": "measured_evaluation",
        "preference_rank": 0,
        "scope": scope,
        "qualification": qualification,
        "load_points": load_points,
    }
    receipt_bytes = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    record = {
        "schema_version": RECORD_SCHEMA,
        "record_id": record_id,
        "evidence_class": "measured_evaluation",
        "preference_rank": 0,
        "status": "active",
        "authorizes_execution": False,
        "receipt_sha256": sha256(receipt_bytes).hexdigest(),
        "scope": scope,
        "qualification": qualification,
        "load_points": load_points,
    }
    (run_dir / "record.json").write_text(json.dumps(record, indent=2))
    (run_dir / "receipt.json").write_text(receipt_bytes.decode())

    import_payload = {"capability_id": "coding_change", "record": record, "receipt": receipt_bytes.decode()}
    request = urllib.request.Request(
        IMPORT_ENDPOINT,
        data=json.dumps(import_payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        result = {"http_status": exc.code, "body": exc.read().decode()[:1000]}
    except urllib.error.URLError as exc:
        result = {"transport_error": str(exc)}
    (run_dir / "import-result.json").write_text(json.dumps(result, indent=2))
    print(f"import attempt: accepted={result.get('accepted')} reason={result.get('reason', '-')}")
    return 0


def _parse_args(argv):
    parser = argparse.ArgumentParser(
        description="GLM 5.3 coding-qualification runner (serial, no retries)."
    )
    parser.add_argument(
        "--self-test", action="store_true",
        help="run the unit self-checks (merge logic, hidden-test mode, transport); no model calls",
    )
    parser.add_argument(
        "--resume", metavar="DIR",
        help="resume a retained run directory, reusing completed case artifacts",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--hidden-tests", action="store_true",
        help="withhold the acceptance tests from the model's input (default)",
    )
    mode.add_argument(
        "--visible-tests", action="store_true",
        help="include the acceptance tests in the model's context (legacy behavior)",
    )
    parser.add_argument(
        "--transport", metavar="URL", default=API_BASE,
        help="OpenAI-compatible chat-completions base URL "
             f"(default: {API_BASE}); a local vLLM endpoint needs no credential",
    )
    parser.add_argument(
        "--model", metavar="ID", default=MODEL_ID,
        help="model id sent in the request payload (default: %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    if args.self_test:
        return 0 if self_test() else 1
    return run_qualification(args)


if __name__ == "__main__":
    sys.exit(main())
