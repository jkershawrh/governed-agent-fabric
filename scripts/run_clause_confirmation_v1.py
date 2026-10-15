"""Freeze, run once and audit the selected v5 candidate on public confirmation."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time
import clause_confirmation as confirmation
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v5 as selected_runner
from scripts.run_three_way_qualification_v1 import execute

ROOT = Path(__file__).resolve().parents[1]
SOURCES = selected_runner.SOURCES + ['clause_confirmation.py', 'scripts/run_clause_confirmation_v1.py',
    'docs/clause-confirmation-protocol-v1.md', 'tests/test_clause_confirmation.py',
    'evidence/clause-evidence-v5/probe-results/trials.jsonl']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('freeze', 'run', 'audit'))
    p.add_argument('--development-local', required=True, type=Path)
    p.add_argument('--development-freeze', required=True, type=Path)
    p.add_argument('--local-dir', required=True, type=Path)
    p.add_argument('--freeze', required=True, type=Path)
    p.add_argument('--connection', type=Path)
    p.add_argument('--output-dir', type=Path)
    args = p.parse_args()
    selected = confirmation.verify_development(args.development_local, args.development_freeze)
    profile = selected['profile']
    source_hashes = {n: confirmation.file_hash(ROOT / n) for n in SOURCES}
    sources = pipeline.sources()
    local_binding = hashlib.sha256(str(args.local_dir.resolve()).encode()).hexdigest()
    ids = {c['id'] for c in confirmation.cases()}
    if args.mode == 'freeze':
        if args.local_dir.exists() or args.freeze.exists():
            raise FileExistsError('Confirmation already frozen')
        inventory = confirmation.verify_unused(ROOT.parent, ids)
        bundles = confirmation.bundles_for(profile)
        confirmation.validate_bundles(bundles)
        raw = (json.dumps(bundles, indent=2) + '\n').encode()
        record = {'schema_version': 'fabric.public-clause-confirmation-freeze/v1',
            'at': datetime.now(timezone.utc).isoformat(), 'source_sha256': source_hashes,
            'pipeline_sources': sources, 'selected_development': selected['receipt'],
            'runtime_profile_sha256': pipeline.digest(profile),
            'profile': {k: v for k, v in profile.items() if k != 'api_base'},
            'runtime_destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
            'local_directory_sha256': local_binding, 'local_bundles_sha256': hashlib.sha256(raw).hexdigest(),
            'cases_sha256': pipeline.digest(confirmation.cases()), 'planned_model_trials': 40,
            'planned_baseline_decisions': 40, 'prior_confirmation_id_occurrences': 0,
            'exposure_inventory_sha256': pipeline.digest(inventory),
            'exposure_journal_files': inventory['journal_files'], 'exposure_journal_rows': inventory['journal_rows'],
            'source_exposure_preserved': True, 'pipeline_split_preserved': 'development',
            'authorizes_execution': False}
        args.local_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
        for name, content in [('bundles.json', raw), ('exposure-inventory.json', (json.dumps(inventory, indent=2) + '\n').encode())]:
            fd = os.open(args.local_dir / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(content)
        with args.freeze.open('x') as stream:
            stream.write(json.dumps(record, indent=2) + '\n')
        print(json.dumps({'frozen_confirmation_cases': 40, 'candidate_calls': 0, 'prerequisites_passed': True}))
        return 0
    frozen = json.loads(args.freeze.read_text())
    raw = (args.local_dir / 'bundles.json').read_bytes()
    inventory = json.loads((args.local_dir / 'exposure-inventory.json').read_text())
    if (frozen.get('schema_version') != 'fabric.public-clause-confirmation-freeze/v1'
            or frozen['source_sha256'] != source_hashes or frozen['pipeline_sources'] != sources
            or frozen['selected_development'] != selected['receipt']
            or frozen['runtime_profile_sha256'] != pipeline.digest(profile)
            or frozen['local_directory_sha256'] != local_binding
            or frozen['local_bundles_sha256'] != hashlib.sha256(raw).hexdigest()
            or frozen['exposure_inventory_sha256'] != pipeline.digest(inventory)
            or frozen['cases_sha256'] != pipeline.digest(confirmation.cases())):
        raise ValueError('Frozen confirmation changed')
    bundles = json.loads(raw)
    confirmation.validate_bundles(bundles)
    marker = args.local_dir / 'access-started.json'
    if args.mode == 'audit':
        access = json.loads(marker.read_text())
        if access['freeze_sha256'] != confirmation.file_hash(args.freeze):
            raise ValueError('Access receipt does not bind this freeze')
        if args.output_dir is None:
            raise ValueError('Audit output required')
        summary, report = confirmation.audit(args.local_dir, bundles)
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        (args.output_dir / 'trials.jsonl').write_text(''.join(json.dumps(row, sort_keys=True) + '\n' for row in report['trials']))
        (args.output_dir / 'access-started.json').write_text(json.dumps(access, indent=2) + '\n')
        print(json.dumps({k: summary[k] for k in ('candidate_statistics', 'stage_passed', 'stop_reason')}, indent=2))
        return 0
    if args.connection is None:
        raise ValueError('Connection required for execution')
    connection = json.loads(args.connection.read_text())
    actual_profile = {k: connection[k] for k in ('id', 'api_base', 'model', 'system_fingerprint')}
    actual_profile['id'] += '-evidence-128'
    actual_profile.update(max_tokens=128, timeout_seconds=30)
    if actual_profile != profile:
        raise ValueError('Connection differs from selected profile')
    os.environ['FOLSOM_PROXY_API_BASE'] = profile['api_base']
    os.environ['FOLSOM_PROXY_KEY_FILE'] = connection['api_key_file']
    from proxy_inference import credentials
    credentials(profile)
    confirmation.verify_unused(ROOT.parent, ids)
    if (args.local_dir / 'run').exists():
        raise FileExistsError('Confirmation run already exists')
    elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(selected['receipt']['last_finished_at'])).total_seconds()
    if elapsed < 0:
        raise ValueError('Future prerequisite completion')
    if elapsed < 31:
        time.sleep(31 - elapsed)
    confirmation.claim_run(marker, confirmation.file_hash(args.freeze))
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED'] = '1'
    report = execute(bundles, args.local_dir / 'run', progress=True, validator=confirmation.validate_bundles,
        reference_scope='Source-separated candidate-unused public confirmation; adopted model review; unknown training exposure')
    return 2 if report['stop_reason'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
