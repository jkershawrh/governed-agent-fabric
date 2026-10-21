"""Evaluation cards: derived post-run evidence with reliability statistics.

Consumes a completed workload-pipeline run (frozen bundle plus report) or a
portable document-pilot packet (freeze plus issuer-signed measured record) and
derives a standard reporting artifact: a construct statement with gaming
analysis, per-case pass@k and pass-all-k reliability with Wilson intervals,
latency and call counts, evidence labels, holdout policy and grading basis.
Cards are derived, never hand-authored; the check commands recompute
everything from the underlying run. A card grants no execution authority and
adds no claims beyond the run it summarizes.

The reporting discipline follows the agent-evaluation survey trend toward
evaluation cards, pass-and-k reliability instead of pass@k, construct
statements before metrics, and disclosed holdout and grading policy
(Chen et al., Emerging Trends in AI Agent Evaluation, Oct 2026).
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
VERSION = 'fabric.evaluation-card/v1'
PIPELINE_VERSION = 'folsom.workload-pipeline/v1'
PILOT_RECORD_VERSION = 'workload-capability/v1'
SCHEMA_PATH = ROOT / 'contracts/evaluation-card-v1.schema.json'
Z = 1.96
MIN_CONSTRUCT_CHARS = 40

SCHEMA = json.loads(SCHEMA_PATH.read_text())
Draft202012Validator.check_schema(SCHEMA)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def loads(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON field')
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def write_new(path, value):
    with Path(path).open('x') as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write('\n')


def wilson(successes, total):
    """Wilson score interval for a binomial proportion (z=1.96)."""
    if not isinstance(total, int) or total <= 0:
        raise ValueError('wilson denominator must be a positive integer')
    if not isinstance(successes, int) or not 0 <= successes <= total:
        raise ValueError('invalid success count')
    proportion = successes / total
    denominator = 1 + Z * Z / total
    centre = (proportion + Z * Z / (2 * total)) / denominator
    half = Z * math.sqrt(proportion * (1 - proportion) / total + Z * Z / (4 * total * total)) / denominator
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def rate_block(passed, total, **extra):
    if total <= 0:
        raise ValueError('rate needs a positive denominator')
    block = {'value': round(passed / total, 4), 'passed': passed, 'total': total, 'wilson_95': wilson(passed, total)}
    block.update(extra)
    return block


def require_construct(construct):
    """A card cannot exist without a construct, a metric and a gaming analysis."""
    if not isinstance(construct, dict):
        raise ValueError('construct statement missing: define the construct before trusting the metric')
    for key in ('statement', 'metric', 'gaming_analysis'):
        value = construct.get(key)
        if not isinstance(value, str) or len(value.strip()) < MIN_CONSTRUCT_CHARS:
            raise ValueError('construct.' + key + ' must be a substantive statement, not a label')
    return {'statement': construct['statement'], 'metric': construct['metric'],
            'gaming_analysis': construct['gaming_analysis'], 'construct_sha256': digest(construct)}


LABELS = {'live-maas': 'LIVE', 'live-proxy': 'LIVE', 'live-local': 'LIVE',
          'replay': 'REHEARSAL', 'local-deterministic': 'OFFLINE'}


def evidence_label(modes):
    labels = {LABELS.get(mode, 'OFFLINE') for mode in modes if isinstance(mode, str)}
    if not labels:
        return 'OFFLINE'
    return labels.pop() if len(labels) == 1 else 'MIXED'


def reliability_note(trials_per_case, incomplete_trials):
    if trials_per_case < 2:
        return False, ('Single run per case (k=1): pass@k is not evidence of reliability; '
                       'repeat runs are required before consistency claims.')
    if incomplete_trials:
        return False, ('Incomplete trials (deadline or adapter failures) are present; '
                       'consistency is not claimable for this cell.')
    return True, 'All k runs per case completed; pass-and-k measures consistency on the measured case set only.'


def succeeded(trial):
    return trial.get('outcome') == 'completed' and trial.get('quality') == 'GREEN'


def validate_card(card):
    Draft202012Validator(SCHEMA).validate(card)


def seal(card):
    card['card_sha256'] = digest({key: value for key, value in card.items() if key != 'card_sha256'})
    validate_card(card)
    return card


def derive_card(bundle, report, construct):
    """Derive a card from a workload-pipeline frozen bundle and run report."""
    construct_block = require_construct(construct)
    if not isinstance(bundle, dict) or not isinstance(report, dict):
        raise ValueError('bundle and report must be objects')
    if report.get('schema_version') != PIPELINE_VERSION:
        raise ValueError('report is not a workload-pipeline report')
    plan = bundle.get('plan', {})
    if report.get('plan_sha256') != bundle.get('plan_sha256') or report.get('plan_id') != plan.get('id'):
        raise ValueError('report/bundle binding mismatch')
    trials = report.get('trials')
    if not isinstance(trials, list) or not trials:
        raise ValueError('report contains no trials')
    workloads = {w['id']: w for w in plan.get('workloads', []) if isinstance(w, dict) and w.get('id')}
    groups = {}
    for trial in trials:
        if not isinstance(trial, dict) or not trial.get('workload_id') or not trial.get('candidate_id') or not trial.get('case_id'):
            raise ValueError('malformed trial row')
        groups.setdefault((trial['workload_id'], trial['candidate_id']), []).append(trial)
    systems = []
    for (workload_id, candidate_id), rows in groups.items():
        workload = workloads.get(workload_id)
        if workload is None:
            raise ValueError('trial references unknown workload ' + workload_id)
        candidate = next((c for c in workload.get('candidates', []) if c.get('id') == candidate_id), None)
        if candidate is None:
            raise ValueError('trial references unknown candidate ' + candidate_id)
        budgets = workload.get('budgets', {})
        trials_per_case = budgets.get('trials')
        if not isinstance(trials_per_case, int) or trials_per_case < 1:
            raise ValueError('frozen budget is missing a trial count')
        by_case = {}
        for trial in rows:
            by_case.setdefault(trial['case_id'], []).append(trial)
        if {len(case_rows) for case_rows in by_case.values()} != {trials_per_case}:
            raise ValueError('trials per case do not match the frozen budget')
        completed = [trial for trial in rows if trial.get('outcome') == 'completed']
        successes = sum(1 for trial in rows if succeeded(trial))
        cases_passed_any = sum(1 for case_rows in by_case.values() if any(succeeded(t) for t in case_rows))
        cases_passed_all = sum(1 for case_rows in by_case.values() if all(succeeded(t) for t in case_rows))
        incomplete = len(rows) - len(completed)
        claimable, note = reliability_note(trials_per_case, incomplete)
        cell = next((c for c in report.get('cells', [])
                     if c.get('workload_id') == workload_id and c.get('candidate_id') == candidate_id), None)
        system = {
            'system_id': candidate_id,
            'scaffold': {'adapter': workload['adapter'], 'procedure_revision': workload['procedure_revision']},
            'model_binding': {'candidate_kind': candidate.get('kind', 'unknown'), 'profile_sha256': digest(candidate.get('profile'))},
            'evidence_label': evidence_label({trial.get('execution_mode') for trial in rows}),
            'repetition': {'trials_per_case': trials_per_case, 'case_count': len(by_case),
                           'total_trials': len(rows), 'incomplete_trials': incomplete},
            'single_attempt_rate': rate_block(successes, len(rows)),
            'pass_at_k': rate_block(cases_passed_any, len(by_case)),
            'pass_all_k': rate_block(cases_passed_all, len(by_case), k=trials_per_case),
            'reliability_claimable': claimable,
            'reliability_note': note,
            'performance': {
                'latency': {'unit': 'seconds',
                            'mean': round(sum(t['local_elapsed_seconds'] for t in completed) / len(completed), 6) if completed else 0.0,
                            'max': round(max((t['local_elapsed_seconds'] for t in completed), default=0.0), 6)},
                'model_calls': sum(trial.get('model_calls', 0) for trial in rows),
                'deadline': {'unit': 'seconds', 'value': budgets.get('deadline_seconds', 0)}},
            'scope': (cell or {}).get('scope', 'run did not report cell scope'),
        }
        if cell and 'gates' in cell:
            system['gates'] = cell['gates']
        if cell and 'color' in cell:
            system['color'] = cell['color']
        systems.append(system)
    bases = sorted({trial['quality_basis'] for trial in trials if trial.get('quality_basis')}) \
        or ['imported exact-output grades; no verifier ran']
    judged = any('model review' in basis for basis in bases)
    card = {
        'schema_version': VERSION,
        'issued_at': datetime.now(timezone.utc).isoformat(),
        'mode': 'workload-pipeline',
        'construct': construct_block,
        'evaluation': {'source_schema_version': report['schema_version'], 'source_id': report['plan_id'],
                       'binding_sha256': report['plan_sha256'], 'measured_sha256': digest(report),
                       'split': report.get('split', 'unknown')},
        'systems': systems,
        'uncertainty': {
            'method': 'Wilson score interval (z=1.96) on binomial case outcomes; '
                      'describes sampling uncertainty of the measured case set only',
            'judge_error_included': False,
            'grading_basis': bases,
            'notes': ('Grading relied on model review; judge error is not quantified, '
                      'so intervals understate total uncertainty.' if judged else
                      'Deterministic or imported exact-output grading; no LLM judge error term applies. '
                      'Reference-authoring error remains unquantified.')},
        'holdout_policy': {
            'split': report.get('split', 'unknown'),
            'case_origins': sorted({case.get('origin', 'unknown')
                                    for workload in workloads.values() for case in workload.get('cases', [])}),
            'statement': 'Declared held-out status does not independently establish non-contamination; '
                         'source separation and access history require their own evidence.'},
        'verdict': {'color': report.get('color', 'AMBER'), 'authorizes_execution': False},
        'limits': report.get('boundary', 'Bounded local execution; no operational claim.'),
    }
    return seal(card)


def derive_pilot_card(freeze, packet, trust, construct, baseline=None):
    """Derive a card from a portable document-pilot freeze and signed packet."""
    construct_block = require_construct(construct)
    if not isinstance(freeze, dict) or not isinstance(packet, dict) or not isinstance(trust, dict):
        raise ValueError('pilot inputs must be objects')
    record, receipt, signature = packet.get('record'), packet.get('receipt'), packet.get('signature')
    if not isinstance(record, dict) or not isinstance(receipt, dict) or not isinstance(signature, str):
        raise ValueError('malformed packet')
    if record.get('schema_version') != PILOT_RECORD_VERSION or record.get('status') != 'active':
        raise ValueError('packet record is not an active measured capability')
    public_hex = trust.get(record.get('issuer_id'))
    if not isinstance(public_hex, str):
        raise ValueError('record issuer is not in the trust map')
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex)).verify(bytes.fromhex(signature), canonical(record))
    except Exception as error:
        raise ValueError('record signature verification failed: ' + type(error).__name__) from error
    if digest(receipt) != record.get('receipt_sha256'):
        raise ValueError('receipt digest mismatch')
    protocol, rows = receipt.get('protocol'), receipt.get('rows')
    if not isinstance(protocol, dict) or not isinstance(rows, list) or not rows:
        raise ValueError('malformed receipt')
    if digest(protocol) != digest(freeze.get('protocol')) or digest(receipt.get('profile')) != digest(freeze.get('profile')):
        raise ValueError('receipt does not match the frozen protocol and profile')
    planned = {(level, case) for level in protocol.get('load_levels', []) for case in protocol.get('case_manifest', {})}
    observed = [(row.get('concurrency'), row.get('case_id')) for row in rows]
    if len(observed) != len(planned) or set(observed) != planned or len(set(observed)) != len(observed):
        raise ValueError('incomplete or duplicate observations')
    deadline = protocol.get('deadline_ms')
    if not isinstance(deadline, (int, float)) or deadline <= 0:
        raise ValueError('protocol deadline missing')

    def accepted(row):
        latency = row.get('latency_ms')
        return (bool(row.get('accepted')) and row.get('status') == 'completed'
                and isinstance(latency, (int, float)) and latency <= deadline)

    by_case = {}
    for row in rows:
        by_case.setdefault(row['case_id'], []).append(row)
    trials_per_case = len(protocol['load_levels'])
    successes = sum(1 for row in rows if accepted(row))
    cases_passed_any = sum(1 for case_rows in by_case.values() if any(accepted(r) for r in case_rows))
    cases_passed_all = sum(1 for case_rows in by_case.values() if all(accepted(r) for r in case_rows))
    completed = [row for row in rows if row.get('status') == 'completed']
    incomplete = len(rows) - len(completed)
    claimable, note = reliability_note(trials_per_case, incomplete)
    system = {
        'system_id': record.get('profile_id', 'unknown-profile'),
        'scaffold': {'adapter': protocol.get('environment', 'portable-document-pilot'),
                     'procedure_revision': protocol.get('rubric_revision', 'unknown-rubric')},
        'model_binding': {'candidate_kind': record.get('origin', 'measured_authored_pilot'),
                          'profile_sha256': record.get('profile_sha256', digest(receipt.get('profile')))},
        'evidence_label': 'LIVE',
        'repetition': {'trials_per_case': trials_per_case, 'case_count': len(by_case),
                       'total_trials': len(rows), 'incomplete_trials': incomplete},
        'single_attempt_rate': rate_block(successes, len(rows)),
        'pass_at_k': rate_block(cases_passed_any, len(by_case)),
        'pass_all_k': rate_block(cases_passed_all, len(by_case), k=trials_per_case),
        'reliability_claimable': claimable,
        'reliability_note': note,
        'performance': {
            'latency': {'unit': 'milliseconds',
                        'mean': round(sum(r['latency_ms'] for r in completed) / len(completed), 3) if completed else 0.0,
                        'max': round(max((r['latency_ms'] for r in completed), default=0.0), 3)},
            'model_calls': sum(row.get('model_calls', 0) for row in rows),
            'deadline': {'unit': 'milliseconds', 'value': deadline}},
        'scope': 'Portable document pilot: bounded live proxy inference on frozen authored cases '
                 'under a single issuer signature; the issuer remains responsible for truth.',
    }
    if isinstance(baseline, list) and baseline:
        system['baseline_comparison'] = {
            'passed': sum(1 for row in baseline if row.get('correct')),
            'total': len(baseline),
            'note': 'Deterministic lexical baseline on the same frozen cases; not a capability equivalent.'}
    card = {
        'schema_version': VERSION,
        'issued_at': datetime.now(timezone.utc).isoformat(),
        'mode': 'portable-pilot',
        'construct': construct_block,
        'evaluation': {'source_schema_version': freeze.get('schema_version', 'portable-workflow-freeze/v1'),
                       'source_id': record.get('record_id', 'unknown-record'),
                       'binding_sha256': freeze.get('freeze_sha256') or digest(freeze),
                       'measured_sha256': record['receipt_sha256'],
                       'split': 'qualification-confirmation'},
        'systems': [system],
        'uncertainty': {
            'method': 'Wilson score interval (z=1.96) on binomial case outcomes; '
                      'describes sampling uncertainty of the measured case set only',
            'judge_error_included': False,
            'grading_basis': ['deterministic exact-match against frozen authored references; no LLM judge'],
            'notes': 'Exact-match grading removes judge error at grading time; '
                     'reference-authoring error and single-issuer signing remain unquantified.'},
        'holdout_policy': {
            'split': 'qualification-confirmation',
            'case_origins': ['authored-synthetic'],
            'statement': 'Qualification and confirmation input digests are disjoint by freeze validation; '
                         'authored cases are not operational traffic and do not establish field generalization.'},
        'verdict': {'quality': record.get('quality', 'unknown'), 'authorizes_execution': False},
        'limits': 'Portable document pilot: bounded live proxy inference on frozen authored cases under a '
                  'single issuer signature. No independent verification, fleet, production or authorization claim.',
    }
    return seal(card)


def strip_volatile(card):
    return {key: value for key, value in card.items() if key not in ('card_sha256', 'issued_at')}


def check_card(card, bundle, report, construct):
    """Verify schema, digest and full recomputation from the underlying run."""
    if not isinstance(card, dict):
        raise ValueError('card must be an object')
    validate_card(card)
    if card.get('card_sha256') != digest({key: value for key, value in card.items() if key != 'card_sha256'}):
        raise ValueError('card digest does not match its contents')
    if card.get('mode') != 'workload-pipeline':
        raise ValueError('card is not a workload-pipeline card')
    if strip_volatile(card) != strip_volatile(derive_card(bundle, report, construct)):
        raise ValueError('card does not match recomputation from the run')
    return card


def check_pilot_card(card, freeze, packet, trust, construct, baseline=None):
    if not isinstance(card, dict):
        raise ValueError('card must be an object')
    validate_card(card)
    if card.get('card_sha256') != digest({key: value for key, value in card.items() if key != 'card_sha256'}):
        raise ValueError('card digest does not match its contents')
    if card.get('mode') != 'portable-pilot':
        raise ValueError('card is not a portable-pilot card')
    if strip_volatile(card) != strip_volatile(derive_pilot_card(freeze, packet, trust, construct, baseline)):
        raise ValueError('card does not match recomputation from the pilot run')
    return card


def load_optional(path):
    return loads(Path(path).read_text()) if Path(path).exists() else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    emit_pipeline = sub.add_parser('emit-pipeline')
    emit_pipeline.add_argument('--bundle', type=Path, required=True)
    emit_pipeline.add_argument('--report', type=Path, required=True)
    emit_pipeline.add_argument('--construct', type=Path, required=True)
    emit_pipeline.add_argument('--output', type=Path, required=True)
    emit_pilot = sub.add_parser('emit-pilot')
    emit_pilot.add_argument('--run-dir', type=Path, required=True)
    emit_pilot.add_argument('--construct', type=Path, required=True)
    emit_pilot.add_argument('--output', type=Path, required=True)
    check_pipeline = sub.add_parser('check-pipeline')
    check_pipeline.add_argument('--card', type=Path, required=True)
    check_pipeline.add_argument('--bundle', type=Path, required=True)
    check_pipeline.add_argument('--report', type=Path, required=True)
    check_pipeline.add_argument('--construct', type=Path, required=True)
    check_pilot = sub.add_parser('check-pilot')
    check_pilot.add_argument('--card', type=Path, required=True)
    check_pilot.add_argument('--run-dir', type=Path, required=True)
    check_pilot.add_argument('--construct', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == 'emit-pipeline':
        card = derive_card(loads(args.bundle.read_text()), loads(args.report.read_text()),
                           loads(args.construct.read_text()))
        write_new(args.output, card)
        print(json.dumps({'mode': card['mode'], 'card_sha256': card['card_sha256'],
                          'systems': len(card['systems'])}))
    elif args.command == 'emit-pilot':
        card = derive_pilot_card(loads((args.run_dir / 'freeze.json').read_text()),
                                 loads((args.run_dir / 'packet.json').read_text()),
                                 loads((args.run_dir / 'public-key.json').read_text()),
                                 loads(args.construct.read_text()),
                                 baseline=load_optional(args.run_dir / 'baseline.json'))
        write_new(args.output, card)
        print(json.dumps({'mode': card['mode'], 'card_sha256': card['card_sha256'],
                          'systems': len(card['systems'])}))
    elif args.command == 'check-pipeline':
        check_card(loads(args.card.read_text()), loads(args.bundle.read_text()),
                   loads(args.report.read_text()), loads(args.construct.read_text()))
        print(json.dumps({'verified': True}))
    else:
        check_pilot_card(loads(args.card.read_text()), loads((args.run_dir / 'freeze.json').read_text()),
                         loads((args.run_dir / 'packet.json').read_text()),
                         loads((args.run_dir / 'public-key.json').read_text()),
                         loads(args.construct.read_text()),
                         baseline=load_optional(args.run_dir / 'baseline.json'))
        print(json.dumps({'verified': True}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
