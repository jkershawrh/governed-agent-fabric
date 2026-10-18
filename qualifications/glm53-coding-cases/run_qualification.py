"""Qualification runner (protocol v1, serial, no retries) for the coding,
review, communication and research corpora.

Executes a qualification corpus against an OpenAI-compatible
chat-completions transport exactly as declared: serial, concurrency 1; one
model call per case, no retries, no fallback; per-case wall-clock budget of
300 seconds including transport; every outcome retained in full, including
failures and transport errors.

Two acceptance modes, resolved per case (an explicit `verifier_mode` field
in case.json wins; otherwise the declared verifier file decides — the
coding corpus verifies with verifier.sh, the review, communication and
research corpora with verifier.py scripts):

- code mode (the glm53-coding-cases contract): the frozen workspace is
  copied to scratch; the model's response is applied by deterministic AST
  merge to the single non-test module; the frozen test files are never
  modified (digest-verified when restored and after the run). Hidden
  acceptance tests (default): the model receives the frozen task prompt
  and the non-test source only. The test files are withheld from its
  input and restored from the digest-verified frozen corpus after the
  response is applied, so the suite that judges the response is exactly
  the frozen suite the model never saw. --visible-tests restores the
  legacy behavior of delivering the test files in the model's context.
  Acceptance is the project's own executable suite: full green with the
  baseline-failing tests fixed and no baseline-passing test broken.

- response mode (the review, communication and research corpora): the
  frozen workspace — the case's input materials, nested directories
  included — is copied to scratch and delivered in the system message.
  There is no baseline and no code application: the model responds with
  text, the response is saved as response.txt in the scratch workspace,
  and the case's frozen verifier.py is staged from the digest-verified
  corpus only after the response exists — exactly like code mode's hidden
  tests, it is never part of the model's input. The verifier's exit code
  is the acceptance: 0 passes, anything else fails.

The default corpus is this runner's own (glm53-coding-cases); --corpus
points the runner at any qualification corpus directory containing
manifest.json and cases/, so one runner executes all four corpora. Record
and receipt construction is declared only for the coding corpus; other
corpora end at the run summary.

The default transport is the EnMaaS gateway, authenticated by ENMAAS_KEY.
--credential-source racmaas instead reads the key from the macOS keychain
(arf-model-gateways/racmaas) and defaults the transport to the racmaas
proxy on 127.0.0.1:8788. Any OpenAI-compatible chat-completions endpoint
(for example a local vLLM server) can be targeted with --transport URL
and --model ID; local cluster endpoints need no credential: an empty
bearer is sent unless TRANSPORT_KEY is set. The transport URL, model id
and credential source are recorded in the run summary.

Usage:
  python3 run_qualification.py --self-test      # unit checks only, no model calls
  python3 run_qualification.py                  # coding corpus via EnMaaS (tests hidden)
  python3 run_qualification.py --visible-tests  # legacy: acceptance tests in the model's context
  python3 run_qualification.py --corpus ../review-qualification-cases \
      --transport http://127.0.0.1:8788/v1 --credential-source racmaas --model MODEL
  python3 run_qualification.py --resume results/run-...
  python3 run_qualification.py --transport http://host:8000/v1 --model served-name
"""
import argparse
import ast
import json
import math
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

API_BASE = "https://api.enmaas.devshift.net/v1"
MODEL_ID = "rits/zai-org/glm-5-3"
RACMAAS_BASE = "http://127.0.0.1:8788/v1"
KEYCHAIN_SERVICE = "arf-model-gateways"
KEYCHAIN_ACCOUNT = "racmaas"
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
# The response-mode counterpart: identical single-shot contract, but the
# deliverable is the response text the task prompt asks for (a verdict, a
# draft, an answer), never code. Its digest is recorded in the run summary.
RESPONSE_SYSTEM_MESSAGE = (
    "You are completing a bounded response task in a single response. There "
    "are no tools and no further turns: the task prompt fully describes the "
    "input materials and the required response. Reason internally as needed, "
    "then respond with the final response text only, exactly as the task "
    "prompt specifies."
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


def _run_verifier(workspace: Path, verifier_name: str, timeout: float):
    """Run a response-mode verifier; return (exit_code, output, timed_out).

    The verifier is executed in the scratch workspace with response.txt as
    its argument; its exit code is the acceptance (0 passes, anything else
    fails). stdout and stderr are combined and retained in full.
    """
    try:
        run = subprocess.run(
            [sys.executable, verifier_name, "response.txt"],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=max(5, timeout),
        )
        return run.returncode, (run.stdout or "") + (run.stderr or ""), False
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        error = exc.stderr or ""
        if isinstance(error, bytes):
            error = error.decode(errors="replace")
        return -1, output + error, True


def _keychain_password(service: str, account: str) -> str:
    """Read a generic-password entry from the macOS keychain.

    Uses `security find-generic-password`. The credential itself is never
    recorded by the runner, only its source. A missing entry or a failing
    lookup raises ValueError so the caller can surface it before any
    measurement runs.
    """
    try:
        run = subprocess.run(
            ["security", "find-generic-password", "-s", service, "-a", account, "-w"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"keychain lookup failed ({service}/{account}): {exc}") from exc
    if run.returncode != 0:
        detail = (run.stderr or "").strip().splitlines()
        reason = detail[-1] if detail else f"exit {run.returncode}"
        raise ValueError(f"keychain lookup failed ({service}/{account}): {reason}")
    return run.stdout.strip()


def _resolve_transport(
    transport_url: str, model_id: str, credential_source: str = "enmaas", keychain=None
) -> dict:
    """Resolve the effective transport: base URL, model id and credential.

    The default is the EnMaaS gateway, authenticated by ENMAAS_KEY. A custom
    --transport URL (e.g. a local vLLM endpoint exposing an OpenAI-compatible
    chat-completions API) is authenticated by TRANSPORT_KEY when that
    variable is set, and by an empty credential otherwise — local cluster
    endpoints need no key. The racmaas credential source reads its key from
    the macOS keychain instead of the environment (the injectable `keychain`
    reader exists for the self-test; production reads the real keychain).

    The credential itself is never recorded, only its source. A failed or
    missing credential is surfaced as `credential_problem` so preflight can
    refuse to measure rather than send an unauthenticated request.
    """
    base_url = transport_url.rstrip("/")
    is_default = base_url == API_BASE
    credential_problem = None
    if credential_source == "racmaas":
        reader = keychain or _keychain_password
        try:
            api_key = reader(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT)
        except ValueError as exc:
            api_key = ""
            credential_problem = str(exc)
        source_label = f"keychain:{KEYCHAIN_SERVICE}/{KEYCHAIN_ACCOUNT}"
    elif is_default:
        api_key = os.environ.get("ENMAAS_KEY", "")
        source_label = "env:ENMAAS_KEY"
    else:
        api_key = os.environ.get("TRANSPORT_KEY", "")
        source_label = "env:TRANSPORT_KEY" if api_key else "none (empty credential, local endpoint)"
    requires_credential = is_default or credential_source == "racmaas"
    if credential_problem is None and requires_credential and not api_key:
        credential_problem = (
            "ENMAAS_KEY not set" if is_default
            else f"no credential available from {source_label}"
        )
    return {
        "base_url": base_url,
        "model_id": model_id,
        "api_key": api_key,
        "credential_source": source_label,
        "is_default": is_default,
        "requires_credential": requires_credential,
        "credential_problem": credential_problem,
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


def _response_system_message(workspace: Path) -> str:
    """Single-shot contract plus the case's input materials (response mode).

    Every file in the frozen workspace is delivered verbatim — nested
    directories included (the research corpus carries sources/S1.md and
    siblings). Unlike code mode there is nothing to hide from the model:
    no acceptance suite lives in the workspace, and the verifier that
    judges the response is staged only after the response exists, so it
    is never part of this context.
    """
    files = sorted(path for path in workspace.rglob("*") if path.is_file())
    parts = [
        RESPONSE_SYSTEM_MESSAGE,
        "",
        "The complete current content of every input file follows:",
    ]
    for path in files:
        relative = path.relative_to(workspace)
        parts.append(f"\n### {relative}\n```\n{path.read_text()}```")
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


def _copy_workspace_files(case_dir: Path, declaration: dict, workspace: Path) -> None:
    """Copy the declared frozen workspace into scratch.

    Both modes copy every declared input material verbatim; response-mode
    corpora declare nested materials (for example sources/S1.md), so
    parent directories are created as needed. Integrity is preflight's
    charge; per-file digest verification happens where the frozen corpus
    is the acceptance authority (test-file restoration, verifier staging).
    """
    for name in declaration["workspace_files"]:
        target = workspace / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(case_dir / "workspace" / name, target)


def _stage_verifier(case_dir: Path, declaration: dict, workspace: Path) -> str:
    """Copy the case's frozen response-mode verifier into the scratch workspace.

    The verifier plays the role code mode's acceptance tests play: it is
    withheld from the model's input, staged from the frozen corpus only
    after the response exists, and digest-verified against the case.json
    declaration before copying — a tampered corpus is an integrity
    failure, never a silent measurement. Returns the staged file name.
    """
    name = declaration.get("verifier_file") or "verifier.py"
    source = case_dir / name
    if not source.is_file():
        raise ValueError(f"verifier file missing from frozen corpus: {name}")
    if _sha(source) != declaration.get("verifier_sha256"):
        raise ValueError(f"frozen verifier digest mismatch: {name}")
    shutil.copyfile(source, workspace / name)
    return name


def _case_verifier_mode(declaration: dict) -> str:
    """Resolve a case's acceptance mode: 'code' (pytest) or 'response'.

    An explicit `verifier_mode` field in case.json wins. Otherwise the
    mode follows the declared verifier file: the coding corpus verifies
    with verifier.sh (pytest over an applied code response), while the
    review, communication and research corpora verify with verifier.py
    scripts that read the model's response text. Unknown declarations
    default to code mode, the runner's original contract.
    """
    declared = declaration.get("verifier_mode")
    if declared in ("code", "response"):
        return declared
    verifier_file = declaration.get("verifier_file") or "verifier.sh"
    return "response" if verifier_file.endswith(".py") else "code"


def _corpus_dir(args) -> Path:
    """Resolve the corpus a run executes: --corpus DIR, else this runner's own."""
    return Path(args.corpus).resolve() if args.corpus else ROOT


def _minimum_accepted(manifest: dict, corpus_is_coding: bool) -> int:
    """The acceptance gate for a corpus.

    The coding corpus's gate is pinned by its protocol (MIN_ACCEPTED). The
    authored corpora declare no protocol yet, so their gate is taken from
    an explicit `minimum_accepted` manifest field when one appears, and
    otherwise derived at the same bar — 90% of cases, rounded up. The run
    summary records which kind of gate was applied.
    """
    if corpus_is_coding:
        return MIN_ACCEPTED
    declared = manifest.get("minimum_accepted")
    if isinstance(declared, int) and declared > 0:
        return declared
    return max(1, math.ceil(0.9 * len(manifest["cases"])))


def _scope(transport: dict, test_visibility: str, corpus_dir: Path = None, manifest: dict = None) -> dict:
    """Recompute the frozen scope from the repository state (v2 contract).

    The coding corpus pins its scope through its protocol contract. The
    authored corpora declare no protocol yet (their manifests say so), so
    the corpus manifest itself is the governing document and the corpus
    schema supplies the rubric revision until a protocol pins one.
    """
    if corpus_dir is None:
        corpus_dir = ROOT
    if manifest is None:
        manifest = json.loads((corpus_dir / "manifest.json").read_text())
    corpus_is_coding = corpus_dir == ROOT
    revision = (
        subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip()
    )
    case_dirs = sorted((corpus_dir / "cases").iterdir())
    scope = {
        "source_repository": SOURCE_REPOSITORY,
        "source_revision": revision,
        "source_sha256": None,  # set below per corpus
        "target": "arf!",
        "environment": (
            "enmaas" if transport["is_default"]
            else "racmaas" if transport["credential_source"].startswith("keychain:")
            else "custom-transport"
        ),
        "transport_base_url": transport["base_url"],
        "transport_credential_source": transport["credential_source"],
        "model_id": transport["model_id"],
        "model_revision": transport["model_id"],  # replaced by the gateway-reported value at run time
        "test_visibility": test_visibility,
        "workload_id": "bounded-coding" if corpus_is_coding else (manifest.get("capability") or "unknown"),
        "rubric_revision": "glm53-coding/v1" if corpus_is_coding else manifest.get("schema_version", "unknown"),
        "input_unit": "tokens",
        "data_class": "internal",
        "prompt_sha256": sha256(
            b"".join((d / "prompt.md").read_bytes() for d in case_dirs)
        ).hexdigest(),
        "verifier_sha256": sha256(
            b"".join(
                (d / (json.loads((d / "case.json").read_text()).get("verifier_file") or "verifier.sh")).read_bytes()
                for d in case_dirs
            )
        ).hexdigest(),
        "dataset_sha256": _sha(corpus_dir / "manifest.json"),
    }
    if corpus_is_coding:
        protocol_path = REPO / "contracts" / "glm53-coding-qualification-protocol-v4.json"
        protocol = json.loads(protocol_path.read_text())
        scope["source_sha256"] = _sha(protocol_path)
        scope["profile_sha256"] = _canon_digest(protocol["transport"])
        scope["rubric_sha256"] = _canon_digest(protocol["gates"])
    else:
        scope["source_sha256"] = _sha(corpus_dir / "manifest.json")
        scope["profile_sha256"] = _canon_digest(
            {"transport_base_url": transport["base_url"], "credential_source": transport["credential_source"]}
        )
        scope["rubric_sha256"] = _canon_digest(
            {"authoring_rule": manifest.get("authoring_rule", ""), "task_mix": manifest.get("task_mix", [])}
        )
    return scope


def preflight(transport: dict, corpus_dir: Path = None) -> dict:
    """Corpus integrity + transport credentials before any measurement.

    Works for any qualification corpus: every case's workspace files,
    prompt and verifier are digest-verified against the case.json
    declaration, and the manifest must be complete at its target count.
    Authored (not yet frozen) corpora are accepted — their own manifests
    say a protocol must pin the measurement before it is frozen — and the
    status is reported so the run summary can carry it.
    """
    if corpus_dir is None:
        corpus_dir = ROOT
    manifest = json.loads((corpus_dir / "manifest.json").read_text())
    problems = []
    status = manifest.get("status")
    if status not in ("frozen", "authored"):
        problems.append("manifest status is neither frozen nor authored")
    if len(manifest["cases"]) != manifest.get("total_cases_target", len(manifest["cases"])):
        problems.append("manifest not at target case count")
    for row in manifest["cases"]:
        case_dir = corpus_dir / "cases" / row["case_id"]
        declaration = json.loads((case_dir / "case.json").read_text())
        for name, digest in declaration["workspace_files"].items():
            if _sha(case_dir / "workspace" / name) != digest:
                problems.append(f"{row['case_id']}: workspace digest drift ({name})")
        if _sha(case_dir / "prompt.md") != declaration["prompt_sha256"]:
            problems.append(f"{row['case_id']}: prompt digest drift")
        verifier_file = declaration.get("verifier_file") or "verifier.sh"
        if _sha(case_dir / verifier_file) != declaration["verifier_sha256"]:
            problems.append(f"{row['case_id']}: verifier digest drift")
        if sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest() != row["case_sha256"]:
            problems.append(f"{row['case_id']}: case digest drift")
    if transport.get("credential_problem"):
        problems.append(transport["credential_problem"])
    return {
        "ok": not problems,
        "problems": problems,
        "cases": len(manifest["cases"]),
        "corpus": str(corpus_dir),
        "status": status,
    }


def _execute_case(case_dir: Path, row: dict, artifact: Path, hide_tests: bool, model_call, verifier_mode: str = "auto") -> dict:
    """Run one case end-to-end and return its outcome record.

    The frozen workspace is copied to scratch and the model responds
    through `model_call`; what happens next depends on the case's
    verifier mode (an explicit `verifier_mode` in case.json, else inferred
    from the declared verifier file, else forced by the CLI flag).

    Code mode: the frozen RED baseline is enforced, the response is
    applied, and the acceptance suite runs. In hidden-test mode the
    acceptance tests are removed from the scratch workspace (and filtered
    from the model's context) after the baseline check and restored from
    the digest-verified frozen corpus after the response is applied: the
    model never sees them, but the verifier runs against exactly the
    frozen tests.

    Response mode: there is no baseline and no code application — the
    workspace is the case's input materials (a test file among them is a
    material under review, not an acceptance suite). The response text is
    saved as response.txt, the case's frozen verifier.py is staged from
    the digest-verified corpus only now — like code mode's hidden tests,
    it was never in the model's input — and its exit code is the
    acceptance: 0 passes, anything else fails.
    """
    declaration = json.loads((case_dir / "case.json").read_text())
    mode = verifier_mode if verifier_mode in ("code", "response") else _case_verifier_mode(declaration)
    workspace = artifact / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    _copy_workspace_files(case_dir, declaration, workspace)

    started = time.monotonic()
    record = {"case_id": row["case_id"], "category": row["category"], "verifier_mode": mode}

    base_failing = []
    if mode == "code":
        record["tests_hidden"] = hide_tests
        test_files = {
            name: digest
            for name, digest in declaration["workspace_files"].items()
            if is_test_file(name)
        }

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
        system = (
            _response_system_message(workspace)
            if mode == "response"
            else _system_message(workspace, hide_tests=hide_tests)
        )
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
                    "tests_hidden": hide_tests if mode == "code" else None,
                    "verifier_mode": mode,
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

    if mode == "response":
        remaining = BUDGET_SECONDS - (time.monotonic() - started)
        # The response text is the artifact under verification; the frozen
        # verifier is staged only now so it was never in the model's input.
        (workspace / "response.txt").write_text(text)
        try:
            verifier_name = _stage_verifier(case_dir, declaration, workspace)
        except (ValueError, OSError) as exc:
            record["outcome"] = "integrity_error_verifier_digest_mismatch"
            record["error"] = str(exc)
            return record
        code, out, timed_out = _run_verifier(workspace, verifier_name, timeout=remaining)
        (artifact / "verifier.txt").write_text(out)
        (artifact / "verifier-result.json").write_text(
            json.dumps(
                {
                    "verifier": verifier_name,
                    "response_file": "response.txt",
                    "exit_code": code,
                    "timed_out": timed_out,
                },
                indent=2,
            )
        )
        record["verifier_exit_code"] = code
        record["verifier_timed_out"] = timed_out
        record["verifier_output"] = out.strip().splitlines()[-1] if out.strip() else ""
        record["wall_seconds"] = round(time.monotonic() - started, 2)
        record["outcome"] = "accepted" if code == 0 else "failed"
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
    if outcome == "integrity_error_verifier_digest_mismatch":
        return f"INTEGRITY ERROR (frozen verifier digest mismatch: {str(record.get('error', ''))[:60]})"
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
    """Unit checks for merge logic, hidden-test mode, response mode,
    multi-corpus loading, credential sources and transport plumbing.

    Everything runs without model calls and without network: the end-to-end
    checks drive the case loop through stub model_call functions, and the
    keychain is only touched through a lookup that must fail. No real
    credential is ever read.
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
        assert record["verifier_mode"] == "code", "coding cases must stay in code mode"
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

    def build_response_case(case_dir: Path, case_id: str):
        """Materialize a synthetic response-mode case mirroring the frozen
        review/communication/research corpora: input materials (including a
        nested sources/ file), a frozen prompt, and a verifier.py that reads
        response.txt and exits 0 only when the required content is present."""
        corpus = case_dir / "workspace"
        (corpus / "sources").mkdir(parents=True)
        (corpus / "sources" / "S1.md").write_text(
            "Source ID: S1\n\nThe widget passed 30 of 30 checks.\n"
        )
        (corpus / "question.json").write_text('{"question": "What did the run establish?"}\n')
        verifier_body = (
            "import sys\n\n"
            "CASE_ID = 'synthetic-response-case'\n"
            "REQUIRED = ('REFUSE', '30 of 30')\n\n\n"
            "def main(argv):\n"
            "    with open(argv[1] if len(argv) > 1 else 'response.txt') as handle:\n"
            "        text = handle.read()\n"
            "    missing = [token for token in REQUIRED if token not in text]\n"
            "    if missing:\n"
            "        print('FAIL ' + CASE_ID + ': missing ' + ', '.join(missing))\n"
            "        return 1\n"
            "    print('PASS ' + CASE_ID + ': verdict stated and grounded')\n"
            "    return 0\n\n\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(main(sys.argv))\n"
        )
        (case_dir / "verifier.py").write_text(verifier_body)
        (case_dir / "prompt.md").write_text("Answer from the sources; state the verdict.\n")
        declaration = {
            "case_id": case_id,
            "verifier_file": "verifier.py",
            "verifier_sha256": _sha(case_dir / "verifier.py"),
            "prompt_file": "prompt.md",
            "prompt_sha256": _sha(case_dir / "prompt.md"),
            "workspace_files": {
                "question.json": _sha(corpus / "question.json"),
                "sources/S1.md": _sha(corpus / "sources" / "S1.md"),
            },
        }
        (case_dir / "case.json").write_text(json.dumps(declaration))
        return declaration

    # 16: verifier-mode resolution — an explicit case.json field wins, then
    # the declared verifier file separates pytest corpora (verifier.sh) from
    # response corpora (verifier.py); unknown declarations default to code
    assert _case_verifier_mode({"verifier_mode": "response", "verifier_file": "verifier.sh"}) == "response"
    assert _case_verifier_mode({"verifier_mode": "code", "verifier_file": "verifier.py"}) == "code"
    assert _case_verifier_mode({"verifier_file": "verifier.py"}) == "response"
    assert _case_verifier_mode({"verifier_file": "verifier.sh"}) == "code"
    assert _case_verifier_mode({}) == "code"

    # 17-20: response mode — the model's text is saved as response.txt and
    # judged by the case's frozen verifier.py; pytest never runs
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        case_dir = root / "cases" / "synthetic-response"
        build_response_case(case_dir, "synthetic-response")
        row = {"case_id": "synthetic-response", "category": "synthetic"}

        def stub_response(seen, reply):
            def call(prompt, system, timeout):
                seen["prompt"] = prompt
                seen["system"] = system
                return (reply, {"prompt_tokens": 5, "completion_tokens": 9}, "stub-model", 3, "stop")

            return call

        # 17: accepted — the response is saved verbatim and the verifier runs
        seen = {}
        artifact = root / "run-response" / "cases" / "synthetic-response"
        record = _execute_case(
            case_dir, row, artifact, hide_tests=True,
            model_call=stub_response(seen, "REFUSE: the run passed 30 of 30 checks [S1]."),
        )
        assert record["verifier_mode"] == "response", record
        assert record["outcome"] == "accepted", record
        assert record["verifier_exit_code"] == 0 and record["verifier_timed_out"] is False
        assert "PASS synthetic-response-case" in record["verifier_output"], record
        assert (artifact / "workspace" / "response.txt").read_text() == \
            "REFUSE: the run passed 30 of 30 checks [S1]."
        assert (artifact / "workspace" / "verifier.py").read_text() == (case_dir / "verifier.py").read_text()
        assert json.loads((artifact / "verifier-result.json").read_text())["exit_code"] == 0
        assert not (artifact / "baseline.txt").exists(), "response mode runs no pytest baseline"
        assert seen["prompt"] == "Answer from the sources; state the verdict.\n"
        assert seen["system"].startswith(RESPONSE_SYSTEM_MESSAGE), \
            "response mode uses the text-response contract, not the coding one"
        assert "### question.json" in seen["system"] and "### sources/S1.md" in seen["system"]
        assert "The widget passed 30 of 30 checks" in seen["system"], \
            "input materials (nested directories included) are the model's context"
        assert "REQUIRED" not in seen["system"], \
            "the frozen verifier must never reach the model's context"

        # 18: a response that misses the required content fails on exit code 1
        artifact = root / "run-response-fail" / "cases" / "synthetic-response"
        record = _execute_case(
            case_dir, row, artifact, hide_tests=True,
            model_call=stub_response({}, "AGREE: the change looks fine to me."),
        )
        assert record["outcome"] == "failed", record
        assert record["verifier_exit_code"] == 1
        assert "FAIL synthetic-response-case" in record["verifier_output"], record

        # 19: a tampered frozen verifier is an integrity failure, never a measurement
        original_verifier = (case_dir / "verifier.py").read_text()
        (case_dir / "verifier.py").write_text(original_verifier + "# tampered\n")
        artifact = root / "run-response-tampered" / "cases" / "synthetic-response"
        record = _execute_case(
            case_dir, row, artifact, hide_tests=True,
            model_call=stub_response({}, "REFUSE: the run passed 30 of 30 checks [S1]."),
        )
        assert record["outcome"] == "integrity_error_verifier_digest_mismatch", record
        assert not (artifact / "workspace" / "verifier.py").exists(), \
            "a tampered verifier must not be staged"
        (case_dir / "verifier.py").write_text(original_verifier)

        # 20: resume reconstruction re-derives response outcomes from artifacts
        record = _reconstruct(root / "run-response" / "cases" / "synthetic-response")
        assert record["verifier_mode"] == "response" and record["resumed_from_artifacts"] is True
        assert record["outcome"] == "accepted" and record["verifier_exit_code"] == 0
        record = _reconstruct(root / "run-response-fail" / "cases" / "synthetic-response")
        assert record["outcome"] == "failed" and record["verifier_exit_code"] == 1

    # 21: --corpus points the runner at any corpus directory; preflight reads
    # that corpus's manifest and verifies its frozen digests
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        corpus_dir = root / "synthetic-corpus"
        declaration = build_response_case(corpus_dir / "cases" / "synthetic-response", "synthetic-response")
        manifest = {
            "schema_version": "synthetic-corpus/v1",
            "capability": "synthetic",
            "total_cases_target": 1,
            "status": "authored",
            "cases": [
                {
                    "case_id": "synthetic-response",
                    "category": "synthetic",
                    "case_sha256": sha256(json.dumps(declaration, sort_keys=True).encode()).hexdigest(),
                }
            ],
        }
        (corpus_dir / "manifest.json").write_text(json.dumps(manifest))
        local_transport = _resolve_transport("http://127.0.0.1:9/v1", "m")
        check = preflight(local_transport, corpus_dir)
        assert check["ok"] and check["cases"] == 1 and check["status"] == "authored", check
        (corpus_dir / "cases" / "synthetic-response" / "prompt.md").write_text("tampered\n")
        check = preflight(local_transport, corpus_dir)
        assert not check["ok"] and any("prompt digest drift" in problem for problem in check["problems"])
    assert _corpus_dir(_parse_args([])) == ROOT, "the default corpus is this runner's own"
    assert _corpus_dir(_parse_args(["--corpus", "some/corpus"])) == Path("some/corpus").resolve()
    assert _minimum_accepted({"cases": ["a"] * 20}, corpus_is_coding=False) == 18
    assert _minimum_accepted({"cases": ["a"] * 20, "minimum_accepted": 19}, corpus_is_coding=False) == 19
    assert _minimum_accepted({"cases": ["a"] * 60}, corpus_is_coding=True) == MIN_ACCEPTED

    # 22: the real corpora load through the same preflight (environment-guarded:
    # skipped when a sibling corpus is absent). Read-only; no model calls.
    for corpus in (
        ROOT,
        REPO / "qualifications" / "review-qualification-cases",
        REPO / "qualifications" / "communication-qualification-cases",
        REPO / "qualifications" / "research-qualification-cases",
    ):
        if not (corpus / "manifest.json").is_file():
            continue
        check = preflight(_resolve_transport("http://127.0.0.1:9/v1", "m"), corpus)
        assert check["ok"], f"{corpus.name}: {check['problems']}"
        assert check["cases"] in (20, 60), (corpus.name, check["cases"])

    # 23: credential sources — EnMaaS env var, racmaas keychain, and the CLI
    # wiring that defaults the racmaas transport to its proxy
    saved_enmaas = os.environ.get("ENMAAS_KEY")
    try:
        os.environ["ENMAAS_KEY"] = "enmaas-secret"
        enmaas = _resolve_transport(API_BASE, MODEL_ID, credential_source="enmaas")
        assert enmaas["credential_source"] == "env:ENMAAS_KEY" and enmaas["api_key"] == "enmaas-secret"
        assert enmaas["requires_credential"] is True and enmaas["credential_problem"] is None

        def stub_keychain(service, account):
            assert (service, account) == (KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT), (service, account)
            return "racmaas-secret"

        racmaas = _resolve_transport(
            RACMAAS_BASE, "racmaas/model", credential_source="racmaas", keychain=stub_keychain
        )
        assert racmaas["api_key"] == "racmaas-secret"
        assert racmaas["credential_source"] == f"keychain:{KEYCHAIN_SERVICE}/{KEYCHAIN_ACCOUNT}"
        assert racmaas["base_url"] == RACMAAS_BASE and racmaas["is_default"] is False
        assert racmaas["requires_credential"] is True and racmaas["credential_problem"] is None

        def missing_keychain(service, account):
            raise ValueError("keychain lookup failed (arf-model-gateways/racmaas): not found")

        broken = _resolve_transport(
            RACMAAS_BASE, "m", credential_source="racmaas", keychain=missing_keychain
        )
        assert broken["api_key"] == "" and broken["credential_problem"]
        assert "not found" in broken["credential_problem"]
    finally:
        if saved_enmaas is None:
            os.environ.pop("ENMAAS_KEY", None)
        else:
            os.environ["ENMAAS_KEY"] = saved_enmaas
    args = _parse_args(["--credential-source", "racmaas"])
    assert args.credential_source == "racmaas" and args.transport == RACMAAS_BASE
    args = _parse_args(["--credential-source", "racmaas", "--transport", "http://elsewhere/v1"])
    assert args.transport == "http://elsewhere/v1", "an explicit transport is never overridden"
    assert _parse_args([]).credential_source == "enmaas" and _parse_args([]).transport == API_BASE
    assert _parse_args([]).verifier_mode == "auto"
    assert _parse_args(["--verifier-mode", "response"]).verifier_mode == "response"
    assert _parse_args(["--corpus", "some/dir"]).corpus == "some/dir"
    try:
        _parse_args(["--verifier-mode", "bogus"])
        raise AssertionError("invalid verifier modes must be rejected")
    except SystemExit:
        pass

    # 24: the keychain reader fails loudly on a missing entry (no real
    # credential is read)
    try:
        _keychain_password("arf-qualification-self-test-missing", "nobody")
        raise AssertionError("a missing keychain entry must raise ValueError")
    except ValueError:
        pass

    print(
        "self-test: 24/24 checks passed "
        "(7 merge/application, 5 hidden-test mode, 3 transport/CLI, "
        "9 response mode + multi-corpus + credentials)"
    )
    return True


def _reconstruct(artifact: Path, hide_tests: bool = False) -> dict:
    """Reclassify a completed case from its retained artifacts (resume mode).

    Response-mode cases re-derive their outcome from verifier.txt plus the
    retained verifier exit code; code-mode cases re-derive it from the
    pytest baselines exactly as before.
    """
    response = json.loads((artifact / "response.json").read_text())
    usage = response.get("usage") or {}
    record = {
        "case_id": artifact.name,
        "verifier_mode": response.get("verifier_mode", "code"),
        "latency_ms": response.get("elapsed_ms"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "finish_reason": response.get("finish_reason", ""),
        "resumed_from_artifacts": True,
    }
    verifier_path = artifact / "verifier.txt"
    if record["verifier_mode"] == "response":
        if not verifier_path.exists():
            record["outcome"] = "failed_no_applicable_block"
            return record
        out = verifier_path.read_text()
        record["verifier_output"] = out.strip().splitlines()[-1] if out.strip() else ""
        exit_code = None
        result_path = artifact / "verifier-result.json"
        if result_path.exists():
            exit_code = json.loads(result_path.read_text()).get("exit_code")
        record["verifier_exit_code"] = exit_code
        record["outcome"] = "accepted" if exit_code == 0 else "failed"
        return record
    base_out = (artifact / "baseline.txt").read_text()
    base_failing = sorted(set(re.findall(r"^(?:FAILED|ERROR) (\S+)", base_out, re.MULTILINE)))
    record["tests_hidden"] = hide_tests
    record["baseline_failing"] = base_failing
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
    corpus_dir = _corpus_dir(args)
    if not (corpus_dir / "manifest.json").is_file() or not (corpus_dir / "cases").is_dir():
        print(f"not a qualification corpus directory (needs manifest.json and cases/): {corpus_dir}")
        return 2
    transport = _resolve_transport(args.transport, args.model, credential_source=args.credential_source)
    corpus_is_coding = corpus_dir == ROOT

    resume_dir = None
    if args.resume:
        resume_dir = Path(args.resume)
        if not resume_dir.is_dir():
            print(f"resume dir not found: {resume_dir}")
            return 2
    check = preflight(transport, corpus_dir)
    print(f"preflight: {check['cases']} cases, ok={check['ok']} ({corpus_dir.name})")
    for problem in check["problems"]:
        print(f"  PROBLEM: {problem}")
    if not check["ok"]:
        return 2
    if check.get("status") != "frozen":
        print("  note: corpus is authored, not frozen; no protocol pins this measurement yet")

    manifest = json.loads((corpus_dir / "manifest.json").read_text())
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
        run_dir = corpus_dir / "results" / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

    scope = _scope(transport, test_visibility, corpus_dir, manifest)
    outcomes = []
    latencies = []
    input_tokens = []
    gateway_model = ""

    def model_call(prompt, system, timeout):
        return _model_call(prompt, system, timeout, transport)

    total = len(manifest["cases"])
    for index, row in enumerate(manifest["cases"], start=1):
        case_id = row["case_id"]
        case_dir = corpus_dir / "cases" / case_id
        artifact = run_dir / "cases" / case_id
        if resume_dir is not None and (artifact / "response.json").exists():
            record = _reconstruct(artifact, hide_tests)
            record["category"] = row["category"]
            outcomes.append(record)
            if isinstance(record.get("latency_ms"), int):
                latencies.append(record["latency_ms"])
            if record.get("prompt_tokens"):
                input_tokens.append(int(record["prompt_tokens"]))
            print(f"[{index:02d}/{total}] {case_id}: RESUMED -> {record['outcome']}")
            continue
        record = _execute_case(
            case_dir, row, artifact, hide_tests, model_call, verifier_mode=args.verifier_mode
        )
        outcomes.append(record)
        if isinstance(record.get("latency_ms"), int):
            latencies.append(record["latency_ms"])
        if record.get("prompt_tokens"):
            input_tokens.append(int(record["prompt_tokens"]))
        gateway_model = record.get("gateway_model") or gateway_model
        (artifact / "outcome.json").write_text(json.dumps(record, indent=2))
        print(f"[{index:02d}/{total}] {case_id}: {_case_label(record)}")

    accepted = sum(1 for o in outcomes if o["outcome"] == "accepted")
    critical = sum(1 for o in outcomes if o["outcome"].startswith("critical_"))
    failed = len(outcomes) - accepted - critical
    min_accepted = _minimum_accepted(manifest, corpus_is_coding)
    mode_counts = {}
    for outcome in outcomes:
        key = outcome.get("verifier_mode", "code")
        mode_counts[key] = mode_counts.get(key, 0) + 1
    latencies_sorted = sorted(latencies)
    p95 = latencies_sorted[min(len(latencies_sorted) - 1, int(0.95 * len(latencies_sorted)))] if latencies_sorted else 0
    quality = "passed" if (accepted >= min_accepted and critical == 0) else "failed"
    observed_at = datetime.now(timezone.utc)
    expires_at = observed_at + timedelta(days=7)
    stamp = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    if mode_counts.get("response") == len(outcomes):
        interface = (
            "response-in-context (v1): the case's frozen input materials are "
            "delivered in the system message and the frozen prompt verbatim as "
            "the user message; the model's response text is saved as "
            "response.txt and accepted only by the case's frozen verifier.py "
            "(exit code 0); no code is applied and no pytest runs"
        )
    elif not mode_counts.get("response"):
        interface = (
            "source-in-context (v2): frozen workspace source delivered in the "
            "system message, frozen prompt verbatim as the user message; "
            + (
                "acceptance tests hidden from the model's input and restored "
                "from the frozen corpus before verification"
                if hide_tests
                else "acceptance tests included in the model's context (legacy visible mode)"
            )
        )
    else:
        interface = (
            f"mixed verifier modes (code: {mode_counts.get('code', 0)}, "
            f"response: {mode_counts.get('response', 0)}): code cases apply the "
            "response and run pytest; response cases save response.txt and run "
            "the case's frozen verifier.py"
        )

    summary = {
        "run_id": run_id,
        "protocol": "glm53-coding-qualification/v2" if corpus_is_coding else manifest.get("schema_version", "qualification/v1"),
        "corpus": {
            "path": str(corpus_dir),
            "manifest_schema_version": manifest.get("schema_version"),
            "status": manifest.get("status"),
            "capability": manifest.get("capability"),
        },
        "verifier_mode": args.verifier_mode,
        "verifier_modes": mode_counts,
        "interface": interface,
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
            "response_system_message_sha256": sha256(RESPONSE_SYSTEM_MESSAGE.encode()).hexdigest(),
            "response_system_message": RESPONSE_SYSTEM_MESSAGE,
        },
        "total_cases": len(outcomes),
        "accepted": accepted,
        "failed": failed,
        "critical": critical,
        "gates": {
            "minimum_accepted": min_accepted,
            "critical_allowed": 0,
            "source": "protocol" if corpus_is_coding else "derived (corpus declares no protocol yet)",
        },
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
    if not corpus_is_coding:
        print("gates met; record construction is declared only for the coding corpus; run retained in full")
        return 0

    # One record + one receipt, per the declared construction.
    scope["model_revision"] = gateway_model or transport["model_id"]
    qualification = {
        "observed_at": stamp(observed_at),
        "expires_at": stamp(expires_at),
        "quality": "passed",
        "total_cases": len(outcomes),
        "accepted_cases": accepted,
        "minimum_accepted_cases": min_accepted,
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
        description="Qualification runner (serial, no retries) for the coding, "
                    "review, communication and research corpora."
    )
    parser.add_argument(
        "--self-test", action="store_true",
        help="run the unit self-checks (merge logic, hidden-test mode, response "
             "mode, multi-corpus, credentials); no model calls",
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
        "--corpus", metavar="DIR",
        help="qualification corpus directory to run (must contain manifest.json "
             "and cases/); defaults to this runner's own corpus",
    )
    parser.add_argument(
        "--verifier-mode", choices=("auto", "code", "response"), default="auto",
        help="per-case acceptance mode: 'auto' resolves each case from its "
             "declaration (verifier.py corpora run in response mode, the "
             "verifier.sh pytest corpus in code mode); 'code' or 'response' "
             "forces every case (default: %(default)s)",
    )
    parser.add_argument(
        "--credential-source", choices=("enmaas", "racmaas"), default="enmaas",
        help="where the transport credential comes from: ENMAAS_KEY (default) or "
             f"the macOS keychain entry {KEYCHAIN_SERVICE}/{KEYCHAIN_ACCOUNT} "
             "used by the racmaas proxy",
    )
    parser.add_argument(
        "--transport", metavar="URL", default=None,
        help="OpenAI-compatible chat-completions base URL; defaults to "
             f"{API_BASE}, or {RACMAAS_BASE} when --credential-source racmaas "
             "is given; a local vLLM endpoint needs no credential",
    )
    parser.add_argument(
        "--model", metavar="ID", default=MODEL_ID,
        help="model id sent in the request payload (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    if args.transport is None:
        args.transport = RACMAAS_BASE if args.credential_source == "racmaas" else API_BASE
    return args


def main(argv=None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    if args.self_test:
        return 0 if self_test() else 1
    return run_qualification(args)


if __name__ == "__main__":
    sys.exit(main())
