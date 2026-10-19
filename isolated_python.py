"""Disposable, digest-pinned OCI worker. No host-execution fallback."""
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import time
import uuid

MAX_OUTPUT = 1024 * 1024


def configuration():
    runtime = os.environ.get('FABRIC_SANDBOX_RUNTIME', 'podman')
    executable = shutil.which(runtime)
    image = os.environ.get('FABRIC_SANDBOX_IMAGE', '')
    if not executable or not re.fullmatch(r'(?:sha256:|[a-zA-Z0-9_./:-]+@sha256:)[a-f0-9]{64}', image):
        raise ValueError('isolated worker requires an installed OCI runtime and FABRIC_SANDBOX_IMAGE pinned by sha256')
    return {'runtime': executable, 'image': image, 'network': 'none',
            'memory_bytes': 268435456, 'cpus': 1, 'pids': 64,
            'filesystem': 'read-only input and image; disposable /tmp',
            'output_limit_bytes': MAX_OUTPUT}


def run(workspace, mode, timeout, argument=None):
    """Execute only the image's fixed worker, with bounded output and lifetime."""
    config = configuration()
    workspace = Path(workspace).resolve(strict=True)
    if not workspace.is_dir() or any(p.is_symlink() for p in workspace.rglob('*')):
        raise ValueError('worker input must be a directory without symlinks')
    if mode not in {'pytest', 'verify'} or not 0 < timeout <= 300:
        raise ValueError('unsupported worker operation or deadline')
    if mode == 'verify' and (not argument or Path(argument).name != argument or not argument.endswith('.py')):
        raise ValueError('verifier must be one local Python filename')
    name = 'fabric-test-' + uuid.uuid4().hex
    command = [config['runtime'], 'run', '--rm', '--pull=never', '--name', name,
               '--network=none', '--read-only', '--cap-drop=ALL',
               '--security-opt=no-new-privileges', '--user=65534:65534',
               '--pids-limit=64', '--memory=256m', '--cpus=1',
               '--ulimit=nofile=128:128', '--ulimit=fsize=16777216:16777216',
               '--tmpfs=/tmp:rw,noexec,nosuid,size=64m,mode=1777',
               '--mount', 'type=bind,src=' + str(workspace) + ',dst=/input,ro=true',
               '--workdir=/input', '--env=HOME=/tmp',
               '--env=PYTHONDONTWRITEBYTECODE=1', '--env=PYTEST_DISABLE_PLUGIN_AUTOLOAD=1',
               config['image'], 'python', '-I', '/opt/fabric/worker.py', mode]
    if argument:
        command.append(argument)
    output = bytearray()
    deadline = time.monotonic() + timeout
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    timed_out = False
    limited = False
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    timed_out = True
                    break
                for key, _ in selector.select(min(remaining, 0.1)):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    room = MAX_OUTPUT - len(output)
                    output.extend(chunk[:room])
                    if len(chunk) > room:
                        limited = True
                        break
                if limited:
                    break
            if timed_out or limited:
                process.kill()
            code = process.wait(timeout=max(0.1, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        timed_out = True
        process.kill()
        code = process.wait(timeout=5)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        process.stdout.close()
        # Remove only the randomly named worker created for this call. Killing
        # the client alone is insufficient: the container could survive it.
        subprocess.run([config['runtime'], 'rm', '-f', name], capture_output=True, timeout=15)
    text = output.decode('utf-8', errors='replace')
    if timed_out or limited:
        text += '\nWORKER_LIMIT: ' + ('deadline' if timed_out else 'output') + '\n'
        code = -1
    return code, text, timed_out


def test_report(output):
    lines = [line[len('FABRIC_TEST_REPORT='):] for line in output.splitlines()
             if line.startswith('FABRIC_TEST_REPORT=')]
    if len(lines) != 1:
        return None
    try:
        report = json.loads(lines[0])
        inventory = report['inventory']
        phases = report['phases']
        if (not inventory or len(set(inventory)) != len(inventory)
                or set(inventory) != set(phases) or report['exit_code'] not in (0, 1)):
            return None
        for events in phases.values():
            if ([row[0] for row in events] != ['setup', 'call', 'teardown']
                    or events[0][1] != 'passed' or events[2][1] != 'passed'
                    or events[1][1] not in ('passed', 'failed')):
                return None
        return report
    except (ValueError, KeyError, TypeError, IndexError):
        return None
