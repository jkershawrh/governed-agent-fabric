"""Prepare and independently score a signed research-only support routing plan."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from portable_workflow import signing_key

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT / 'contracts/support-routing-v1.json'
SOURCE = ['support_routing.py', 'portable_workflow.py', 'proxy_inference.py', 'requirements.txt',
          'contracts/support-routing-v1.json', 'contracts/portable-pilot-issuer-v1.json',
          'data/support-routing-v1/train.csv', 'data/support-routing-v1/test.csv',
          'data/support-routing-v1/source-manifest.json', 'data/support-routing-v1/LICENSE']


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write_new(path, value):
    with Path(path).open('x') as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write('\n')


def normalized(text):
    return ' '.join(text.casefold().split())


def select_cases(train, test, protocol):
    labels = set(protocol['labels'])
    training = [r for r in train if r['category'] in labels]
    train_texts = {normalized(r['text']) for r in train}
    excluded, references, inputs, seen = [], {}, [], set()
    for label in sorted(labels):
        candidates = sorted((r for r in test if r['category'] == label),
                            key=lambda r: hashlib.sha256((protocol['experiment_id'] + '\0' + normalized(r['text'])).encode()).hexdigest())
        eligible = []
        for row in candidates:
            norm = normalized(row['text'])
            identity = hashlib.sha256(row['text'].encode()).hexdigest()
            if norm in train_texts or norm in seen:
                excluded.append({'input_sha256': identity, 'reason': 'train_overlap' if norm in train_texts else 'duplicate'})
                continue
            seen.add(norm)
            eligible.append(row)
        if len(eligible) < protocol['cases_per_label']:
            raise ValueError('Insufficient disjoint source cases')
        for row in eligible[:protocol['cases_per_label']]:
            identity = hashlib.sha256(row['text'].encode()).hexdigest()
            case_id = 'banking-' + identity[:20]
            inputs.append({'case_id': case_id, 'text': row['text'], 'input_sha256': identity})
            references[case_id] = row['category']
    inputs.sort(key=lambda x: x['case_id'])
    return {'training': training, 'inputs': inputs, 'references': references,
            'excluded': sorted(excluded, key=lambda x: x['input_sha256'])}


def source_pin():
    hashes = {}
    for name in SOURCE:
        raw = (ROOT / name).read_bytes()
        if raw != subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT):
            raise ValueError('Producer source must be committed: ' + name)
        hashes[name] = hashlib.sha256(raw).hexdigest()
    return {'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'sha256': hashes}


def prepare(connection_path, consumer_pin_path, signer, output):
    protocol = read(PROTOCOL)
    source = ROOT / 'data/support-routing-v1'
    manifest = read(source / 'source-manifest.json')
    for name in ('train.csv', 'test.csv', 'LICENSE'):
        key = 'banking_data/' + name if name.endswith('.csv') else name
        if file_sha(source / name) != manifest['files'][key]['sha256']:
            raise ValueError('Upstream source bytes changed')
    train = list(csv.DictReader((source / 'train.csv').open()))
    test = list(csv.DictReader((source / 'test.csv').open()))
    selected = select_cases(train, test, protocol)
    if len(selected['inputs']) != protocol['planned_cases']:
        raise ValueError('Planned denominator changed')
    connection = read(connection_path)
    profile = {k: connection[k] for k in ('id', 'api_base', 'model', 'system_fingerprint')}
    profile.update(max_tokens=protocol['model_max_tokens'], timeout_seconds=protocol['model_timeout_seconds'])
    from proxy_inference import validate_profile
    validate_profile(profile)
    key = signing_key(signer)
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    issuer = 'local-pilot-' + hashlib.sha256(public).hexdigest()[:16]
    if read(ROOT / 'contracts/portable-pilot-issuer-v1.json') != {issuer: public.hex()}:
        raise ValueError('Unpinned issuer')
    now = datetime.now(timezone.utc)
    payload = {'schema_version': 'workflow-evaluation-plan/v1', 'issuer_id': issuer,
               'experiment_id': protocol['experiment_id'], 'created_at': now.isoformat(),
               'expires_at': (now + timedelta(days=1)).isoformat(), 'protocol': protocol,
               'profile': profile, 'training': selected['training'], 'inputs': selected['inputs'],
               'reference_sha256': digest(selected['references']), 'source_manifest': manifest,
               'producer_source': source_pin(), 'consumer_source': read(consumer_pin_path),
               'authorizes_execution': False, 'production_qualified': False}
    packet = {'payload': payload, 'signature': key.sign(canonical(payload)).hex()}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_new(output / 'packet.json', packet)
    write_new(output / 'references.json', selected['references'])
    write_new(output / 'selection.json', {'excluded': selected['excluded'],
              'training_count': len(selected['training']), 'selected_count': len(selected['inputs']),
              'freshness': protocol['freshness'], 'reference_sha256': payload['reference_sha256']})
    return packet


def paired_p(wins, losses):
    n = wins + losses
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / (2 ** n) if n else 1.0


def grade(rows, references, protocol):
    if (len(rows) != protocol['planned_cases'] or len(references) != len(rows)
            or len({r['case_id'] for r in rows}) != len(rows)
            or {r['case_id'] for r in rows} != set(references)):
        raise ValueError('Incomplete or duplicate denominator')
    model_correct, comparisons, errors, per_case = 0, {}, 0, []
    for name in protocol['baselines']:
        comparisons[name] = {'correct': 0, 'model_only_correct': 0, 'baseline_only_correct': 0}
    for row in rows:
        if row['model_calls'] != 1:
            raise ValueError('Each case must retain one attempted call')
        expected = references[row['case_id']]
        good = (row['model']['status'] == 'completed' and row['model'].get('queue') == expected
                and 0 < row['latency_ms'] <= protocol['model_timeout_seconds'] * 1000)
        model_correct += good
        errors += row['model']['status'] != 'completed'
        detail = {'case_id': row['case_id'], 'expected': expected, 'model_correct': good, 'baselines': {}}
        for name, stats in comparisons.items():
            bgood = row['baselines'][name]['queue'] == expected
            stats['correct'] += bgood
            stats['model_only_correct'] += good and not bgood
            stats['baseline_only_correct'] += bgood and not good
            detail['baselines'][name] = bgood
        per_case.append(detail)
    for stats in comparisons.values():
        stats['net_correct_gain'] = model_correct - stats['correct']
        stats['one_sided_p'] = paired_p(stats['model_only_correct'], stats['baseline_only_correct'])
        stats['benefit_met'] = (stats['net_correct_gain'] >= protocol['gain_min_correct_over_each_baseline']
                               and stats['one_sided_p'] <= protocol['paired_one_sided_p_max'])
    quality = model_correct >= protocol['quality_min_correct']
    value = 'GREEN' if quality and all(s['benefit_met'] for s in comparisons.values()) else (
        'RED' if not quality or any(s['net_correct_gain'] < 0 for s in comparisons.values()) else 'AMBER')
    return {'planned_cases': len(references), 'observed_cases': len(rows), 'model_correct': model_correct,
            'model_errors': errors, 'comparisons': comparisons, 'quality_gate': 'GREEN' if quality else 'RED',
            'incremental_routing_value_gate': value, 'business_value_gate': 'AMBER', 'per_case': per_case,
            'production_qualified': False, 'authorizes_execution': False, 'workload_actions': 0}


def score(plan_dir, result_dir, output):
    packet = read(Path(plan_dir) / 'packet.json')
    payload = packet['payload']
    references = read(Path(plan_dir) / 'references.json')
    try:
        for name in ('packet.json', 'references.json'):
            path = (Path(plan_dir) / name).resolve()
            relative = path.relative_to(ROOT)
            if path.read_bytes() != subprocess.check_output(['git', 'show', 'HEAD:' + str(relative)], cwd=ROOT):
                raise ValueError('Evaluation plan must be committed unchanged')
        public = read(ROOT / 'contracts/portable-pilot-issuer-v1.json')[payload['issuer_id']]
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet['signature']), canonical(payload))
        if payload['producer_source']['sha256'] != source_pin()['sha256']:
            raise ValueError('Frozen scoring source changed')
    except (KeyError, InvalidSignature, subprocess.CalledProcessError) as error:
        raise ValueError('Untrusted or uncommitted evaluation plan') from error
    result_dir = Path(result_dir)
    summary = read(result_dir / 'summary.json')
    if digest(references) != payload['reference_sha256'] or read(result_dir / 'packet.json') != packet:
        raise ValueError('Plan or reference binding changed')
    if not summary['source_unchanged'] or summary['packet_sha256'] != digest(packet):
        raise ValueError('Consumer source or packet changed')
    if summary['source_pin']['sha256'] != payload['consumer_source']['sha256']:
        raise ValueError('Consumer source is not the preregistered source')
    for name, expected in summary['artifact_sha256'].items():
        if file_sha(result_dir / name) != expected:
            raise ValueError('Result artifact changed: ' + name)
    rows = [read(result_dir / (case['case_id'] + '.json')) for case in payload['inputs']]
    for case, row in zip(payload['inputs'], rows):
        if row['input_sha256'] != case['input_sha256']:
            raise ValueError('Input binding changed')
    result = grade(rows, references, payload['protocol'])
    result.update(schema_version='support-routing-score/v1', packet_sha256=digest(packet),
                  scored_at=datetime.now(timezone.utc).isoformat(), consumer_summary_sha256=file_sha(result_dir / 'summary.json'),
                  producer_source=payload['producer_source'], consumer_source=payload['consumer_source'],
                  source_unchanged=summary['source_unchanged'], evidence_scope=payload['protocol']['freshness'])
    write_new(output, result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    prep = sub.add_parser('prepare')
    for name in ('connection', 'consumer-pin', 'signing-key', 'output'):
        prep.add_argument('--' + name, type=Path, required=True)
    scoring = sub.add_parser('score')
    for name in ('plan', 'results', 'output'):
        scoring.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'prepare':
        prepare(args.connection, args.consumer_pin, args.signing_key, args.output)
    else:
        result = score(args.plan, args.results, args.output)
        print(json.dumps({k: v for k, v in result.items() if k not in ('per_case', 'producer_source', 'consumer_source')}, indent=2))
