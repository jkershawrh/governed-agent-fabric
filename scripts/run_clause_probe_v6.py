"""Freeze, run once and audit the nine-case live v6 adapter prerequisite."""
import argparse
import json
import os
from pathlib import Path

import clause_probe_v6 as probe
import clause_live_v6 as live
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v3 as development
from scripts.run_three_way_qualification_v1 import execute


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('freeze', 'run', 'audit'))
    p.add_argument('--local-dir', type=Path, required=True)
    p.add_argument('--freeze', type=Path, required=True)
    p.add_argument('--connection', type=Path)
    p.add_argument('--output-dir', type=Path)
    args = p.parse_args()
    if args.mode == 'audit':
        if args.output_dir is None: raise ValueError('Audit output directory required')
        summary, report, claim = probe.audit(args.local_dir, args.freeze)
        args.output_dir.mkdir(parents=True, exist_ok=False)
        for name, value in [('summary.json', summary), ('diagnostic-started.json', claim)]:
            (args.output_dir/name).write_text(json.dumps(value, indent=2)+'\n')
        (args.output_dir/'trials.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in report['trials']))
        print(json.dumps({'stage_passed':summary['stage_passed'], 'statistics':summary['candidate_statistics']}, indent=2))
        return 0
    if args.connection is None: raise ValueError('Private connection required')
    connection = json.loads(args.connection.read_text())
    profile = {k:connection[k] for k in ('id', 'api_base', 'model', 'system_fingerprint')}
    profile['id'] += '-evidence-128'
    profile.update(max_tokens=128, timeout_seconds=30)
    if args.mode == 'freeze':
        record = probe.prepare(profile, args.local_dir, args.freeze)
        print(json.dumps({'planned_model_calls':record['planned_model_calls'], 'candidate_calls':0}))
        return 0
    bundles = probe.load(args.local_dir, args.freeze)
    if pipeline.digest(profile) != pipeline.digest(bundles[0]['plan']['workloads'][1]['candidates'][0]['profile']):
        raise ValueError('Connection profile changed')
    os.environ['FOLSOM_PROXY_API_BASE'] = profile['api_base']
    os.environ['FOLSOM_PROXY_KEY_FILE'] = connection['api_key_file']
    from proxy_inference import credentials
    credentials(profile)
    probe.claim(args.local_dir, args.freeze)
    os.environ['FOLSOM_PROXY_INFERENCE_ENABLED'] = '1'
    result = execute(bundles, args.local_dir/'probe', progress=True,
                     validator=lambda b:development.validate_bundles(b, implementation=live),
                     reference_scope='Exposed/authored diagnostics and retained adopted model-review case')
    return 2 if result['stop_reason'] else 0


if __name__ == '__main__': raise SystemExit(main())
