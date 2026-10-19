"""Portable, bounded document qualification. No application-host integration."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import threading
import time
import uuid

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from jsonschema import validate, ValidationError
import proxy_inference

ROOT = Path(__file__).resolve().parent
PROCEDURE_PATH = ROOT / 'contracts/document-intake-procedure-v2.json'
CASES_PATH = ROOT / 'contracts/document-intake-cases-v2.json'
ACCEPTANCE_PATH = ROOT / 'contracts/portable-document-pilot-v2.json'
PROCEDURE = json.loads(PROCEDURE_PATH.read_text())
SOURCE_NAMES = ['portable_workflow.py', 'proxy_inference.py', 'requirements.txt',
                'contracts/document-intake-procedure-v2.json', 'contracts/document-intake-cases-v2.json',
                'contracts/portable-document-pilot-v2.json', 'contracts/workload-capability-v1.schema.json',
                'contracts/portable-pilot-issuer-v1.json']


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def input_digest(document):
    return hashlib.sha256(document.encode('utf-8')).hexdigest()


def loads(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON field')
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def write_new(path, value):
    with Path(path).open('x') as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write('\n')


def baseline(document):
    if not isinstance(document, str) or not 0 < len(document) <= PROCEDURE['maximum_input_chars']:
        raise ValueError('Document outside the declared input contract')
    review = dict(status='review', order_id=None, quantity=None, delivery_date=None)
    keys = {'document': [], 'order id': [], 'quantity': [], 'delivery date': []}
    for line in document.splitlines():
        key, sep, value = line.partition(':')
        if sep and key.strip().casefold() in keys:
            keys[key.strip().casefold()].append(value.strip())
    if any(len(value) != 1 for value in keys.values()):
        return review
    kind, order, quantity, delivery = (keys[k][0] for k in ('document', 'order id', 'quantity', 'delivery date'))
    if (kind.casefold() != 'purchase order' or not re.fullmatch(r'[A-Z]{2}-[0-9]{4}', order)
            or not re.fullmatch(r'[0-9]+', quantity) or not 1 <= int(quantity) <= 10000
            or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', delivery)):
        return review
    try:
        date.fromisoformat(delivery)
    except ValueError:
        return review
    return dict(status='extract', order_id=order, quantity=int(quantity), delivery_date=delivery)


def verify(document, answer):
    try:
        validate(answer, PROCEDURE['output_schema'])
        return answer == baseline(document)
    except (ValidationError, ValueError, TypeError):
        return False


def freeze(profile, output):
    proxy_inference.validate_profile(profile)
    pack = loads(CASES_PATH.read_text())
    for stage in ('qualification', 'confirmation'):
        if len(pack[stage]) != 12 or len({c['id'] for c in pack[stage]}) != 12:
            raise ValueError('Case denominator changed')
        for case in pack[stage]:
            if baseline(case['document']) != case['expected']:
                raise ValueError('Declared reference conflicts with input grammar')
            if stage == 'qualification' and case['expected']['status'] != 'extract':
                raise ValueError('Model qualification requires validated-input scope')
    if {input_digest(c['document']) for c in pack['qualification']} & {input_digest(c['document']) for c in pack['confirmation']}:
        raise ValueError('Qualification and confirmation inputs overlap')
    protocol = {'schema_version': 'workload-measurement-protocol/v1',
                'task_kind': PROCEDURE['task_kind'], 'rubric_revision': PROCEDURE['rubric_revision'],
                'environment': 'portable-document-pilot/v2', 'input_unit': 'characters',
                'sensitivities': ['public'], 'procedure_sha256': digest(PROCEDURE),
                'case_manifest': {c['id']: {'input_sha256': input_digest(c['document']),
                                          'reference_sha256': digest(c['expected']), 'input_size': len(c['document'])}
                                  for c in pack['qualification']},
                'load_levels': [1, 2], 'load_semantics': 'client_in_flight',
                'deadline_ms': 30000, 'required_correct_per_load': 12}
    result = {'schema_version': 'portable-workflow-freeze/v1', 'profile': profile, 'protocol': protocol,
              'acceptance': loads(ACCEPTANCE_PATH.read_text()),
              'cases': pack, 'source_sha256': {name: sha(ROOT / name) for name in SOURCE_NAMES},
              'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()}
    result['freeze_sha256'] = digest(result)
    write_new(output, result)
    return result


def check_freeze(frozen, require_committed=True):
    if (frozen.get('schema_version') != 'portable-workflow-freeze/v1'
            or frozen.get('freeze_sha256') != digest({k: v for k, v in frozen.items() if k != 'freeze_sha256'})
            or set(frozen['source_sha256']) != set(SOURCE_NAMES)):
        raise ValueError('Freeze binding changed')
    for name, expected in frozen['source_sha256'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Frozen source changed: ' + name)
        if require_committed:
            data = subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT)
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError('Frozen source not committed: ' + name)
    proxy_inference.validate_profile(frozen['profile'])


def decode_response(profile, response):
    if response.get('model') != profile['model'] or response.get('system_fingerprint') != profile['system_fingerprint']:
        raise ValueError('Reported model identity changed')
    choices = response.get('choices')
    if (not isinstance(choices, list) or len(choices) != 1 or choices[0].get('index') != 0
            or choices[0].get('finish_reason') != 'stop'):
        raise ValueError('Incomplete or ambiguous model response')
    usage = response.get('usage', {})
    if (any(type(usage.get(k)) is not int or usage[k] < 0 for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
            or usage['completion_tokens'] > profile['max_tokens']
            or usage['prompt_tokens'] + usage['completion_tokens'] != usage['total_tokens']):
        raise ValueError('Unverified token budget')
    answer = loads(choices[0]['message']['content'])
    return {'answer': answer, 'usage': usage, 'reported_model': response['model'],
            'reported_system_fingerprint': response['system_fingerprint']}


def complete(profile, document):
    body = {'model': profile['model'], 'temperature': 0, 'seed': 0, 'stream': False,
            'max_tokens': profile['max_tokens'],
            'messages': [{'role': 'system', 'content': PROCEDURE['system_message']},
                         {'role': 'user', 'content': document}],
            'response_format': {'type': 'json_schema', 'json_schema': {'name': 'document_intake',
                                'strict': True, 'schema': PROCEDURE['output_schema']}}}
    result = decode_response(profile, proxy_inference.request(profile, '/chat/completions', body))
    result['request_sha256'] = digest(body)
    return result


def make_packet(receipt, key, observed_at, record_id):
    """Serialize complete measured results; issuer remains responsible for truth."""
    protocol, rows = receipt['protocol'], receipt['rows']
    planned = {(level, case) for level in protocol['load_levels'] for case in protocol['case_manifest']}
    if len(rows) != len(planned) or {(r['concurrency'], r['case_id']) for r in rows} != planned:
        raise ValueError('Incomplete or duplicate observations')
    batches = {}
    for row in rows:
        batches.setdefault((row['concurrency'], row['batch_id']), []).append(row)
    for (level, _), batch in batches.items():
        if len(batch) != level or max(r['started_ns'] for r in batch) >= min(r['ended_ns'] for r in batch):
            raise ValueError('Declared client load lacks measured overlap')
    quality = 'passed' if all(r['accepted'] and r['status'] == 'completed'
                             and r['latency_ms'] <= protocol['deadline_ms'] for r in rows) else 'failed'
    points = []
    for level in sorted(protocol['load_levels']):
        values = sorted(r['latency_ms'] for r in rows if r['concurrency'] == level)
        points.append({'concurrency': level,
                       'input_size_max': max(c['input_size'] for c in protocol['case_manifest'].values()),
                       'response_p95_ms': values[math.ceil(len(values) * .95) - 1]})
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    issuer = 'local-pilot-' + hashlib.sha256(bytes.fromhex(public)).hexdigest()[:16]
    record = {'schema_version': 'workload-capability/v1', 'origin': 'measured_authored_pilot',
              'record_id': record_id, 'issuer_id': issuer, 'profile_id': receipt['profile']['id'],
              'profile_sha256': digest(receipt['profile']),
              **{k: protocol[k] for k in ('task_kind', 'rubric_revision', 'environment', 'input_unit',
                                         'sensitivities', 'procedure_sha256')},
              'observed_at': observed_at.isoformat(), 'expires_at': (observed_at + timedelta(days=1)).isoformat(),
              'quality': quality, 'load_points': points, 'preference_rank': 0,
              'receipt_sha256': digest(receipt), 'protocol_sha256': digest(protocol),
              'status': 'active', 'production_qualified': False, 'authorizes_execution': False}
    validate(record, loads((ROOT / 'contracts/workload-capability-v1.schema.json').read_text()))
    return {'record': record, 'receipt': receipt, 'signature': key.sign(canonical(record)).hex()}, {issuer: public}


def signing_key(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError('Signer must be an owner-private regular file')
        raw = stream.read(33)
    return Ed25519PrivateKey.from_private_bytes(raw)


def run(frozen, output, key):
    check_freeze(frozen)
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    issuer = 'local-pilot-' + hashlib.sha256(public).hexdigest()[:16]
    if loads((ROOT / 'contracts/portable-pilot-issuer-v1.json').read_text()) != {issuer: public.hex()}:
        raise ValueError('Signer differs from the prospectively pinned issuer')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    claim = {'freeze_sha256': frozen['freeze_sha256'], 'planned_model_calls': 24,
             'started_at': datetime.now(timezone.utc).isoformat(), 'retries': 0}
    claims = ROOT / 'runs/portable-claims'
    claims.mkdir(parents=True, exist_ok=True)
    write_new(claims / (frozen['freeze_sha256'] + '.json'), claim)
    write_new(output / 'claim.json', claim)
    write_new(output / 'freeze.json', frozen)
    rows, baseline_rows = [], []
    profile, protocol = frozen['profile'], frozen['protocol']
    cases = frozen['cases']['qualification']
    observed_at = datetime.now(timezone.utc)

    def invoke(case, level, batch_id, barrier):
        barrier.wait(timeout=10)
        started = time.monotonic_ns()
        details = {'case_id': case['id'], 'concurrency': level}
        try:
            details.update(complete(profile, case['document']))
            accepted = verify(case['document'], details['answer']) and details['answer'] == case['expected']
            status = 'completed'
        except Exception as error:
            details['error_type'] = type(error).__name__
            accepted, status = False, 'error'
        ended = time.monotonic_ns()
        binding = protocol['case_manifest'][case['id']]
        row = {'case_id': case['id'], 'concurrency': level,
               'input_sha256': binding['input_sha256'], 'reference_sha256': binding['reference_sha256'],
               'latency_ms': math.ceil((ended - started) / 1_000_000), 'accepted': accepted,
               'status': status, 'model_calls': 1, 'output_sha256': digest(details),
               'batch_id': batch_id, 'started_ns': started, 'ended_ns': ended}
        return row, details

    for case in cases:
        start = time.monotonic_ns()
        answer = baseline(case['document'])
        baseline_rows.append({'case_id': case['id'], 'correct': answer == case['expected'],
                              'latency_ns': time.monotonic_ns() - start, 'answer': answer})
    for level in protocol['load_levels']:
        for offset in range(0, len(cases), level):
            batch = cases[offset:offset+level]
            batch_id = f'load-{level}-batch-{offset//level}'
            write_new(output / (batch_id + '-intent.json'), {'cases': [c['id'] for c in batch],
                                                            'concurrency': level, 'attempt': 1})
            barrier = threading.Barrier(level)
            with ThreadPoolExecutor(max_workers=level) as pool:
                futures = [pool.submit(invoke, case, level, batch_id, barrier) for case in batch]
                for future in futures:
                    row, detail = future.result()
                    rows.append(row)
                    write_new(output / f"load-{level}-{row['case_id']}.json", {'measurement': row, 'response': detail})
                    print(json.dumps({'case_id': row['case_id'], 'load': level, 'accepted': row['accepted'],
                                      'status': row['status'], 'latency_ms': row['latency_ms']}), flush=True)
    check_freeze(frozen)
    receipt = {'schema_version': 'workload-measurement/v1', 'profile': profile, 'protocol': protocol, 'rows': rows,
               'provenance': {'source_id': 'governed-agent-fabric', 'source_revision': frozen['source_revision'],
                              'source_sha256': frozen['source_sha256'], 'freeze_sha256': frozen['freeze_sha256']}}
    packet, trust = make_packet(receipt, key, observed_at, 'document-pilot-' + uuid.uuid4().hex)
    write_new(output / 'packet.json', packet)
    write_new(output / 'public-key.json', trust)
    write_new(output / 'baseline.json', baseline_rows)
    summary = {'schema_version': 'portable-document-qualification/v2', 'freeze_sha256': frozen['freeze_sha256'],
               'planned_model_calls': 24, 'observed_model_calls': len(rows), 'retries': 0,
               'quality': packet['record']['quality'], 'load_points': packet['record']['load_points'],
               'correct': sum(r['accepted'] for r in rows), 'baseline_correct': sum(r['correct'] for r in baseline_rows),
               'baseline_planned': len(cases), 'model_identity_scope': 'reported alias and fingerprint; hardware/weights unverified',
               'provider_capacity': 'unknown; measurements cover client in-flight load only',
               'production_qualified': False, 'authorizes_execution': False,
               'artifact_sha256': {p.name: sha(p) for p in output.iterdir() if p.is_file()}}
    write_new(output / 'summary.json', summary)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze', 'run'))
    parser.add_argument('--connection', type=Path, required=True, help='Private runtime connection; never committed')
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--signing-key', type=Path)
    parser.add_argument('--enable-inference', action='store_true')
    args = parser.parse_args(argv)
    connection = loads(args.connection.read_text())
    profile = {k: connection[k] for k in ('id', 'api_base', 'model', 'system_fingerprint')}
    profile.update(max_tokens=128, timeout_seconds=30)
    if args.mode == 'freeze':
        freeze(profile, args.freeze)
        return 0
    if not args.enable_inference or not args.output or not args.signing_key:
        parser.error('run requires explicit inference enablement, new output and private signer')
    frozen = loads(args.freeze.read_text())
    if profile != frozen['profile']:
        raise ValueError('Runtime profile differs from freeze')
    relative = args.freeze.resolve().relative_to(ROOT)
    committed = subprocess.check_output(['git', 'show', 'HEAD:' + str(relative)], cwd=ROOT)
    if hashlib.sha256(committed).hexdigest() != sha(args.freeze):
        raise ValueError('Freeze itself must be committed unchanged')
    os.environ['FOLSOM_PROXY_API_BASE'] = profile['api_base']
    os.environ['FOLSOM_PROXY_KEY_FILE'] = connection['api_key_file']
    proxy_inference.credentials(profile)  # validate destination and owner-private file before claim
    result = run(frozen, args.output, signing_key(args.signing_key))
    return 0 if result['quality'] == 'passed' else 2


if __name__ == '__main__':
    raise SystemExit(main())
