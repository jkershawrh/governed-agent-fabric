"""One-attempt live integration prerequisite using exposed diagnostics only."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import clause_decision as clause
import clause_live_v6 as live
import clause_requirements as requirements
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v3 as development

ROOT = Path(__file__).resolve().parent
CLAIM_ROOT = ROOT.parent / '.clause-diagnostic-claims'
SOURCES = ['clause_probe_v6.py', 'scripts/run_clause_probe_v6.py',
           'scripts/run_clause_evidence_v3.py', 'scripts/run_three_way_qualification_v1.py',
           'scripts/run_clause_requirements_v2.py', 'docs/clause-live-probe-v6.md',
           'docs/clause-live-adapter-v6.md', 'tests/test_clause_probe_v6.py',
           'tests/test_clause_live_v6.py']
REPLAY_INPUTS = {
    'probe': 'evidence/clause-evidence-v5/probe-results/trials.jsonl',
    'development': 'evidence/clause-evidence-v5/qualification-results/trials.jsonl',
    'consumed_confirmation': 'evidence/clause-confirmation-v1/results/trials.jsonl'}


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_hashes():
    return {**pipeline.sources(), **{n: file_hash(ROOT/n) for n in SOURCES}}


def verify_replay():
    folder = ROOT/'evidence/clause-evidence-v6'
    summary = json.loads((folder/'replay-summary.json').read_text())
    rows = json.loads((folder/'replay-results.json').read_text())
    if (summary['replay_gate'] != 'GREEN' or summary['replay_instances'] != 89
            or len(rows) != 89 or pipeline.digest(rows) != summary['rows_sha256']):
        raise ValueError('Replay prerequisite failed or changed')
    if (set(summary['input_file_sha256']) != set(REPLAY_INPUTS.values())
            or set(summary['source_sha256']) != {'clause_evidence_relations.py', 'clause_evidence_alignment.py',
                                                'tests/test_clause_evidence_v6.py', 'docs/clause-evidence-protocol-v6.md'}):
        raise ValueError('Replay source inventory changed')
    for name, expected in {**summary['source_sha256'], **summary['input_file_sha256']}.items():
        if file_hash(ROOT/name) != expected:
            raise ValueError('Replay source or retained input changed')
    references = clause.load_references()['cohorts']
    cases = {c['id']: c for c in requirements.load_authored() + references['qualification40'] + references['confirmation40']}
    originals = []
    for phase, name in REPLAY_INPUTS.items():
        phase_rows = [json.loads(s) for s in (ROOT/name).read_text().splitlines()]
        phase_rows = [r for r in phase_rows if r['workload_id'] == 'model-v5']
        if len(phase_rows) != (9 if phase == 'probe' else 40):
            raise ValueError('Original response denominator changed')
        originals.extend((phase, r) for r in phase_rows)
    for row, (phase, original) in zip(rows, originals):
        if (row['phase'] != phase or row['case_id'] != original['case_id']
                or row['prior_final'] != original['output']
                or row['result']['model_evidence'] != original['model_evidence']):
            raise ValueError('Replay coverage or original response changed')
        case = cases[row['case_id']]
        if (row['reference'] != case['reference'] or row['input_sha256'] != pipeline.digest(case['input'])
                or row['result'] != live.check(case['input'], row['result']['model_evidence'])
                or row['result']['answer'] != case['reference'] or row['correct'] is not True):
            raise ValueError('Replay decisions cannot be reconstructed')
    return {n: file_hash(folder/n) for n in ('replay-summary.json', 'replay-results.json')}


def prepare(profile, local, freeze):
    replay = verify_replay()
    if profile['model'] != 'qwen3-4b-instruct-2507-cpu' or profile['system_fingerprint'] != 'b11610-091b6a7fc':
        raise ValueError('Unexpected pilot runtime identity')
    bundles = development.bundles_for('probe', profile, implementation=live)
    development.validate_bundles(bundles, implementation=live)
    local, freeze = Path(local), Path(freeze)
    if local.exists() or freeze.exists():
        raise FileExistsError('Probe already prepared')
    raw = (json.dumps(bundles, indent=2)+'\n').encode()
    record = {'schema_version': 'fabric.relationship-live-probe/v6',
              'at': datetime.now(timezone.utc).isoformat(), 'source_sha256': source_hashes(),
              'replay_prerequisite': replay, 'local_bundles_sha256': hashlib.sha256(raw).hexdigest(),
              'profile_sha256': pipeline.digest(profile),
              'profile': {k:v for k,v in profile.items() if k != 'api_base'},
              'runtime_destination_sha256': hashlib.sha256(profile['api_base'].encode()).hexdigest(),
              'planned_model_calls': 9, 'planned_baseline_decisions': 9,
              'new_v2_candidate_calls': 0, 'authorizes_execution': False}
    local.mkdir(mode=0o700, parents=True, exist_ok=False)
    fd = os.open(local/'bundles.json', os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as f: f.write(raw)
    freeze.parent.mkdir(parents=True, exist_ok=True)
    with freeze.open('x') as f: json.dump(record, f, indent=2); f.write('\n')
    return record


def load(local, freeze):
    frozen = json.loads(Path(freeze).read_text())
    raw = (Path(local)/'bundles.json').read_bytes()
    if (frozen.get('schema_version') != 'fabric.relationship-live-probe/v6'
            or frozen.get('source_sha256') != source_hashes()
            or frozen.get('replay_prerequisite') != verify_replay()
            or frozen.get('local_bundles_sha256') != hashlib.sha256(raw).hexdigest()
            or frozen.get('planned_model_calls') != 9 or frozen.get('planned_baseline_decisions') != 9):
        raise ValueError('Frozen probe source, prerequisite or plan changed')
    bundles = json.loads(raw)
    if len(bundles) != 9:
        raise ValueError('Nine diagnostic cases required')
    development.validate_bundles(bundles, implementation=live)
    profile = bundles[0]['plan']['workloads'][1]['candidates'][0]['profile']
    if frozen['profile_sha256'] != pipeline.digest(profile):
        raise ValueError('Frozen probe profile changed')
    return bundles


def claim(local, freeze):
    record = {'schema_version': 'fabric.relationship-probe-started/v6',
              'at': datetime.now(timezone.utc).isoformat(), 'freeze_sha256': file_hash(freeze),
              'attempt_consumed': True, 'automatic_retries': 0, 'authorizes_execution': False}
    CLAIM_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    for path in (CLAIM_ROOT/(record['freeze_sha256']+'.json'), Path(local)/'diagnostic-started.json'):
        fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f: json.dump(record, f, indent=2); f.write('\n')
    return record


def summarize(report, bundles):
    if report.get('planned_cases') != 9 or report.get('planned_decisions') != 18:
        raise ValueError('Probe planned denominator changed')
    summary = development.summarize(report, bundles, 'probe', implementation=live)
    by_key = {(w['cases'][0]['id'], w['id']): w for b in bundles for w in b['plan']['workloads']}
    for row in report['trials']:
        w = by_key[(row['case_id'], row['workload_id'])]
        if w['candidates'][0]['kind'] == 'deterministic' and row['outcome'] == 'completed':
            if row['output'] != clause.baseline(w['cases'][0]['input']):
                raise ValueError('Deterministic baseline changed')
    summary.update(new_v2_candidate_calls=0, fresh_quality_gate='AMBER',
                   scope='Exposed/authored live adapter prerequisite only; no fresh quality, scale, value or learning pass')
    return summary


def audit(local, freeze):
    local = Path(local)
    bundles = load(local, freeze)
    marker = json.loads((local/'diagnostic-started.json').read_text())
    if marker != json.loads((CLAIM_ROOT/(file_hash(freeze)+'.json')).read_text()) or marker['freeze_sha256'] != file_hash(freeze):
        raise ValueError('Probe shared/local claim changed')
    _, report = development.audit(local, 'probe', bundles, implementation=live)
    if any(datetime.fromisoformat(r['started_at']) < datetime.fromisoformat(marker['at']) for r in report['trials']):
        raise ValueError('Probe request predates claim')
    return summarize(report, bundles), report, marker
