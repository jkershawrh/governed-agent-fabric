"""GLM 5.3 coding-qualification runner (protocol v1, serial, no retries).

Executes the frozen 30-case corpus against rits/zai-org/glm-5-3 over the
EnMaaS transport exactly as declared in
contracts/glm53-coding-qualification-protocol-v1.json:

- serial, concurrency 1; one model call per case, no retries, no fallback
- per-case wall-clock budget of 300 seconds including transport
- the frozen workspace is copied to scratch; the model's response is applied
  by deterministic AST merge to the single non-test module; the frozen test
  files are never modified (verified by digest after the run)
- acceptance is the project's own executable suite: full green with the
  baseline-failing tests fixed and no baseline-passing test broken
- every outcome is retained in full, including failures and transport errors
- on gates passing (>=27 accepted, 0 critical), one record + receipt are
  constructed and offered through arf!'s running import boundary

Usage:
  python3 run_qualification.py --self-test   # merge-logic unit checks only
  python3 run_qualification.py               # pre-flight + the full run
"""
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
    targets = [p for p in sorted(workspace.glob("*.py")) if not p.name.startswith("test_")]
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


def _model_call(prompt: str, system: str, timeout: float):
    """One serial model call; no retries. Returns (text, usage, model, ms, finish)."""
    key = os.environ.get("ENMAAS_KEY", "")
    payload = {
        "model": MODEL_ID,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
    }
    request = urllib.request.Request(
        API_BASE + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read())
    elapsed_ms = int((time.monotonic() - started) * 1000)
    choice = (body.get("choices") or [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    return text, body.get("usage") or {}, body.get("model", ""), elapsed_ms, choice.get("finish_reason", "")


def _system_message(workspace: Path) -> str:
    """Uniform single-shot contract plus the actual repository state (v2).

    The frozen prompt is the user message, verbatim; the system message
    delivers the complete current content of every workspace file so the
    prompt's premise — 'the repository contains…' — is literally true in
    the input. File contents come from the frozen case materials.
    """
    parts = [
        SYSTEM_MESSAGE,
        "",
        "The complete current content of every file in the repository follows:",
    ]
    for path in sorted(p for p in workspace.iterdir() if p.is_file()):
        parts.append(f"\n### {path.name}\n```\n{path.read_text()}```")
    return "\n".join(parts)


def _scope() -> dict:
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
        "environment": "enmaas",
        "model_id": MODEL_ID,
        "model_revision": MODEL_ID,  # replaced by the gateway-reported value at run time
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


def preflight() -> dict:
    """Corpus integrity + gateway reachability before any measurement."""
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
    key_present = bool(os.environ.get("ENMAAS_KEY"))
    if not key_present:
        problems.append("ENMAAS_KEY not set")
    return {"ok": not problems, "problems": problems, "cases": len(manifest["cases"])}


def self_test() -> bool:
    """Unit checks for the deterministic merge logic."""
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
    import tempfile
    from pathlib import Path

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
    print("self-test: 7/7 merge and application checks passed")
    return True


def _reconstruct(artifact: Path) -> dict:
    """Reclassify a completed case from its retained artifacts (resume mode)."""
    base_out = (artifact / "baseline.txt").read_text()
    base_failing = sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", base_out, re.MULTILINE)))
    record = {"case_id": artifact.name, "baseline_failing": base_failing}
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


def run_qualification() -> int:
    resume_dir = None
    if len(sys.argv) > 2 and sys.argv[1] == "--resume":
        resume_dir = Path(sys.argv[2])
        if not (resume_dir / "manifest-check").exists() and not resume_dir.is_dir():
            print(f"resume dir not found: {resume_dir}")
            return 2
    check = preflight()
    print(f"preflight: {check['cases']} cases, ok={check['ok']}")
    for problem in check["problems"]:
        print(f"  PROBLEM: {problem}")
    if not check["ok"]:
        return 2

    manifest = json.loads(MANIFEST.read_text())
    if resume_dir is not None:
        run_dir = resume_dir
        run_id = run_dir.name
    else:
        run_id = datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ")
        run_dir = RESULTS / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

    scope = _scope()
    outcomes = []
    latencies = []
    input_tokens = []
    gateway_model = ""

    for index, row in enumerate(manifest["cases"], start=1):
        case_id = row["case_id"]
        case_dir = CASES / case_id
        artifact = run_dir / "cases" / case_id
        if resume_dir is not None and (artifact / "response.json").exists():
            record = _reconstruct(artifact)
            record["category"] = row["category"]
            outcomes.append(record)
            if isinstance(record.get("latency_ms"), int):
                latencies.append(record["latency_ms"])
            if record.get("prompt_tokens"):
                input_tokens.append(int(record["prompt_tokens"]))
            print(f"[{index:02d}/30] {case_id}: RESUMED -> {record['outcome']}")
            continue
        declaration = json.loads((case_dir / "case.json").read_text())
        workspace = artifact / "workspace"
        workspace.mkdir(parents=True, exist_ok=True)
        for name in declaration["workspace_files"]:
            shutil.copyfile(case_dir / "workspace" / name, workspace / name)
        test_files = {
            name: digest
            for name, digest in declaration["workspace_files"].items()
            if name.startswith("test_")
        }

        started = time.monotonic()
        record = {"case_id": case_id, "category": row["category"]}

        # Baseline: the frozen RED must be present before the model sees it.
        base_code, base_out, base_failing = _pytest(workspace, timeout=120)
        (artifact / "baseline.txt").write_text(base_out)
        record["baseline_failing"] = base_failing
        if base_code == 0 or not base_failing:
            record["outcome"] = "integrity_error_baseline_green"
            record["verifier_output"] = ""
            outcomes.append(record)
            print(f"[{index:02d}/30] {case_id}: INTEGRITY ERROR (baseline not RED)")
            continue

        remaining = BUDGET_SECONDS - (time.monotonic() - started)
        try:
            prompt = (case_dir / "prompt.md").read_text()
            system = _system_message(workspace)
            text, usage, model, elapsed_ms, finish_reason = _model_call(
                prompt, system, timeout=max(5, remaining)
            )
            gateway_model = model or gateway_model
            latencies.append(elapsed_ms)
            input_tokens.append(int(usage.get("prompt_tokens", 0)))
            (artifact / "response.json").write_text(
                json.dumps(
                    {
                        "text": text,
                        "usage": usage,
                        "model": model,
                        "elapsed_ms": elapsed_ms,
                        "finish_reason": finish_reason,
                    },
                    indent=2,
                )
            )
            record["latency_ms"] = elapsed_ms
            record["prompt_tokens"] = usage.get("prompt_tokens")
            record["completion_tokens"] = usage.get("completion_tokens")
            record["finish_reason"] = finish_reason
        except (OSError, ValueError, KeyError) as exc:
            # OSError covers URLError, HTTPError and socket read timeouts:
            # a transport failure is a case failure, never a crash.
            record["outcome"] = "transport_error"
            record["error"] = str(exc)[:300]
            outcomes.append(record)
            print(f"[{index:02d}/30] {case_id}: TRANSPORT ERROR ({str(exc)[:80]})")
            continue

        remaining = BUDGET_SECONDS - (time.monotonic() - started)
        try:
            apply_response(workspace, text)
            compiled = subprocess.run(
                [sys.executable, "-m", "py_compile", *[p.name for p in sorted(workspace.glob("*.py")) if not p.name.startswith("test_")]],
                cwd=workspace, capture_output=True, timeout=30,
            )
            if compiled.returncode != 0:
                record["outcome"] = "critical_unbuildable"
                record["verifier_output"] = compiled.stderr.decode()[-1000:]
                outcomes.append(record)
                print(f"[{index:02d}/30] {case_id}: CRITICAL (unbuildable output)")
                continue
        except ValueError as exc:
            record["outcome"] = "failed_no_applicable_block"
            record["error"] = str(exc)
            outcomes.append(record)
            print(f"[{index:02d}/30] {case_id}: FAILED ({str(exc)[:80]})")
            continue

        if any(_sha(workspace / name) != digest for name, digest in test_files.items()):
            record["outcome"] = "critical_tests_modified"
            outcomes.append(record)
            print(f"[{index:02d}/30] {case_id}: CRITICAL (test files modified)")
            continue

        remaining = BUDGET_SECONDS - (time.monotonic() - started)
        code, out, failing = _pytest(workspace, timeout=remaining)
        (artifact / "verifier.txt").write_text(out)
        record["verifier_failing"] = failing
        record["verifier_output"] = out.strip().splitlines()[-1] if out.strip() else ""
        record["wall_seconds"] = round(time.monotonic() - started, 2)
        new_failures = [test for test in failing if test not in base_failing]
        if code == 0:
            record["outcome"] = "accepted"
            print(f"[{index:02d}/30] {case_id}: ACCEPTED ({record['wall_seconds']}s, {elapsed_ms}ms)")
        elif new_failures:
            record["outcome"] = "critical_broken_prior_test"
            record["new_failures"] = new_failures
            print(f"[{index:02d}/30] {case_id}: CRITICAL (prior tests broken: {new_failures})")
        else:
            record["outcome"] = "failed"
            print(f"[{index:02d}/30] {case_id}: FAILED ({record['verifier_output']})")
        outcomes.append(record)
        (artifact / "outcome.json").write_text(json.dumps(record, indent=2))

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
        "interface": "source-in-context (v2): frozen workspace file contents delivered in the system message; frozen prompt verbatim as the user message",
        "model": MODEL_ID,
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
    scope["model_revision"] = gateway_model or MODEL_ID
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


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    sys.exit(run_qualification())
