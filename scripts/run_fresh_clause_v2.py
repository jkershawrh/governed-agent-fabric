"""Freeze, run once and audit the separately gated fresh public stages."""
import argparse
import json
from pathlib import Path
import fresh_clause_runner_v2 as runner


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('freeze','run','audit'))
    p.add_argument('--stage', choices=('qualification','confirmation'))
    p.add_argument('--local-dir', required=True, type=Path)
    p.add_argument('--freeze', required=True, type=Path)
    p.add_argument('--probe-local', required=True, type=Path)
    p.add_argument('--qualification-local', type=Path)
    p.add_argument('--qualification-freeze', type=Path)
    p.add_argument('--connection', type=Path)
    p.add_argument('--output-dir', type=Path)
    args = p.parse_args()
    if args.mode == 'freeze':
        if args.stage is None: raise ValueError('Freeze stage required')
        if (args.qualification_local is None) != (args.qualification_freeze is None):
            raise ValueError('Both qualification locations are required')
        prior = None if args.qualification_local is None else (args.qualification_local,args.qualification_freeze)
        runner.prepare(args.stage,args.local_dir,args.freeze,args.probe_local,prior=prior)
        print(json.dumps({'frozen_cases':40,'candidate_calls':0,'authorizes_execution':False}))
        return 0
    if args.mode == 'audit':
        if args.output_dir is None: raise ValueError('Audit output required')
        summary = runner.write_audit(args.local_dir,args.freeze,args.probe_local,args.output_dir)
        print(json.dumps({k:summary[k] for k in ('stage','stage_passed','recorded_decisions','unrun_decisions')}))
        return 0
    if args.connection is None: raise ValueError('Connection required')
    report = runner.run(args.local_dir,args.freeze,args.probe_local,args.connection)
    return 2 if report['stop_reason'] else 0


if __name__ == '__main__': raise SystemExit(main())
