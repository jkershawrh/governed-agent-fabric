"""Paced, fail-stop development comparison on the original forty exposed cases."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time

import public_benchmark as benchmark
from reference_audit import case_ids
import workload_pipeline as pipeline

ROOT = Path(__file__).resolve().parents[1]
INTERVAL = 31


def bundles_for(cases, profile):
    case_ids(cases)
    if len(cases) > 40:
        raise ValueError('Development comparison limited to forty cases')
    bundles = []
    for case in cases:
        workloads = []
        for adapter in ('cuad-lexical', 'litellm-proxy'):
            live = adapter == 'litellm-proxy'
            workloads.append({'id': adapter, 'adapter': adapter,
                'procedure_revision': 'public-cuad-fewshot-proxy-v1' if live else 'local-cuad-v1',
                'verifier': 'public-cuad-relevance-v1', 'output_schema': benchmark.SCHEMA,
                'budgets': {'deadline_seconds': 40, 'trials': 1}, 'cases': [deepcopy(case)],
                'candidates': [{'id': 'qwen3-cpu-development-v1' if live else 'lexical-v1',
                    'kind': 'live-model' if live else 'deterministic',
                    'profile': deepcopy(profile) if live else {'id': 'lexical-v1'}}]})
        bundles.append(pipeline.freeze({'id': 'qwen-development-'+case['id'],
                                       'split': 'development', 'workloads': workloads}))
    return bundles


def validate_bundles(bundles):
    if not isinstance(bundles, list) or not 1 <= len(bundles) <= 40:
        raise ValueError('Invalid development case count')
    cases, profile = [], None
    for bundle in bundles:
        if (bundle.get('schema_version') != pipeline.VERSION
                or bundle.get('source_sha256_by_file') != pipeline.sources()
                or bundle.get('plan_sha256') != pipeline.digest(bundle.get('plan'))):
            raise ValueError('Frozen plan/source mismatch')
        try:
            workloads = bundle['plan']['workloads']
            current = workloads[1]['candidates'][0]['profile']
            candidate = workloads[0]['cases'][0]
            expected = bundles_for([candidate], current)[0]['plan']
        except (KeyError, IndexError, TypeError):
            raise ValueError('Invalid paced comparison plan') from None
        if bundle['plan'] != expected or (profile is not None and profile != current):
            raise ValueError('Paced comparison contract changed')
        profile = current
        cases.append(candidate)
    case_ids(cases)


def execute(bundles, output, *, progress=False):
    validate_bundles(bundles)
    output = Path(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {'schema_version': 'fabric.paced-development-comparison/v1',
        'started_at': datetime.now(timezone.utc).isoformat(), 'planned_cases': len(bundles),
        'planned_decisions': 2*len(bundles), 'trials': [], 'cells': [], 'visited_cases': 0,
        'stop_reason': None, 'minimum_seconds_after_completion': INTERVAL,
        'authorizes_execution': False, 'reference_integrity': 'AMBER', 'automatic_retries': 0}
    last_finished = None
    for index, bundle in enumerate(bundles):
        now = time.monotonic()
        if last_finished is not None:
            delay = INTERVAL - (now-last_finished)
            if delay > 0:
                time.sleep(delay)
        directory = output/('%02d' % (index+1))
        intent = {'case_id': bundle['plan']['workloads'][0]['cases'][0]['id'],
                  'plan_sha256': bundle['plan_sha256'], 'at': datetime.now(timezone.utc).isoformat()}
        with (output/'intents.jsonl').open('a') as stream:
            stream.write(json.dumps(intent)+'\n')
        report['visited_cases'] += 1
        try:
            result = pipeline.run(bundle, directory)
            report['trials'].extend(result['trials']); report['cells'].extend(result['cells'])
            if any(row['outcome'] != 'completed' for row in result['trials']):
                report['stop_reason'] = 'mechanical-failure'
        except BaseException as error:
            # A stopped/uncertain request is never retried by this experiment.
            partial = directory/'trials.jsonl'
            if partial.is_file():
                report['trials'].extend(json.loads(line) for line in partial.read_text().splitlines())
            report['stop_reason'] = type(error).__name__
        last_finished = time.monotonic()
        report['unrun_cases'] = len(bundles)-report['visited_cases']
        report['unrun_decisions'] = report['planned_decisions']-len(report['trials'])
        report['last_updated_at'] = datetime.now(timezone.utc).isoformat()
        (output/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        if progress:
            print(json.dumps({'visited_cases': report['visited_cases'], 'planned_cases': len(bundles),
                              'last_outcomes': [r['outcome'] for r in report['trials'][-2:]],
                              'stop_reason': report['stop_reason']}), flush=True)
        if report['stop_reason']:
            break
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze', 'run'))
    parser.add_argument('--connection', type=Path, required=True)
    parser.add_argument('--local-dir', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    args = parser.parse_args()
    connection = json.loads(args.connection.read_text())
    profile = {key: connection[key] for key in ('id', 'api_base', 'model', 'system_fingerprint')}
    profile.update(max_tokens=64, timeout_seconds=30)
    os.environ['FOLSOM_PROXY_API_BASE'] = profile['api_base']
    os.environ['FOLSOM_PROXY_KEY_FILE'] = connection['api_key_file']
    # Check private file and destination boundaries without serializing the key.
    from proxy_inference import credentials
    credentials(profile)
    source_names = ['scripts/run_qwen_development_v1.py', 'docs/qwen-development-protocol-v1.md',
                    'contracts/local-cuad-cases-v1.json', 'contracts/local-cuad-cases-v2.json',
                    'evidence/blinded-reference-review-v1/intake/raw-review.json']
    source_hashes = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in source_names}
    if args.mode == 'freeze':
        if args.freeze.exists() or args.local_dir.exists():
            raise FileExistsError('Frozen experiment already exists')
        cases = []
        for name in source_names[2:4]:
            group = json.loads((ROOT/name).read_text())
            if group['cases_sha256'] != benchmark.digest(group['cases']):
                raise ValueError('Historical case bundle changed')
            cases.extend(group['cases'])
        if len(cases) != 40:
            raise ValueError('Expected all forty exposed cases')
        bundles = bundles_for(cases, profile)
        validate_bundles(bundles)
        local_bytes = (json.dumps(bundles, indent=2)+'\n').encode()
        frozen = {'schema_version': 'fabric.qwen-development-freeze/v1',
            'at': datetime.now(timezone.utc).isoformat(), 'source_sha256': source_hashes,
            'pipeline_sources': pipeline.sources(), 'local_bundles_sha256': hashlib.sha256(local_bytes).hexdigest(),
            'runtime_profile_sha256': pipeline.digest(profile),
            'profile': {k: v for k, v in profile.items() if k != 'api_base'},
            'runtime_destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'planned_case_ids': [c['id'] for c in cases], 'cases_sha256': benchmark.digest(cases),
            'planned_model_calls': 40, 'planned_baseline_decisions': 40,
            'minimum_seconds_after_completion': INTERVAL, 'authorizes_execution': False}
        args.local_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
        target = args.local_dir/'bundles.json'
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as stream: stream.write(local_bytes)
        with args.freeze.open('x') as stream: stream.write(json.dumps(frozen, indent=2)+'\n')
        print(json.dumps({'frozen_cases': 40, 'planned_decisions': 80, 'live_calls': 0}))
        return 0
    frozen = json.loads(args.freeze.read_text())
    local_bytes = (args.local_dir/'bundles.json').read_bytes()
    if (frozen['source_sha256'] != source_hashes or frozen['pipeline_sources'] != pipeline.sources()
            or frozen['runtime_profile_sha256'] != pipeline.digest(profile)
            or frozen['local_bundles_sha256'] != hashlib.sha256(local_bytes).hexdigest()):
        raise ValueError('Frozen experiment binding changed')
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED'] = '1'
    result = execute(json.loads(local_bytes), args.local_dir/'run', progress=True)
    return 2 if result['stop_reason'] else 0


if __name__ == '__main__': raise SystemExit(main())
