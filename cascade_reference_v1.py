"""Cascade reference construction v1: classification-time-cut cases, strata and capability records.

Implements the declared Cascade compression validation protocol over row dictionaries
supplied by read-only extraction from the cascade-compression soak's frozen
classifier-evidence spools and JSON state files. The module never touches a
cluster, service or database itself: callers pass plain rows, keeping every
rule testable and deterministic. Model-facing inputs contain only whitelisted
signal fields that existed at classification time; assigned classes,
confidences, compression decisions, shadow-check outcomes and memory facts
stay on the reference and provenance side. Capability records follow the
consumer's draft contract semantics with a real-evidence origin that the
consumer's current synthetic-only contract refuses by design; admission
requires its explicit contract bump. No authority, no export, no promotion.
"""
import hashlib
import json
import re
from datetime import datetime


VERSION = 'fabric.cascade-construction/v1'

# Model-facing whitelist: signal fields as they existed at classification time
# (source collector identity, domain, signal type, payload text, timestamps and
# source-cluster metadata). Everything else is reference-side only.
SIGNAL_FIELDS = ('collector_instance', 'domain', 'signal_type', 'severity', 'namespace',
                 'cluster', 'source')
CONTENT_FIELDS = ('message', 'name', 'namespace', 'node', 'phase', 'reason', 'resource_kind',
                  'restarts', 'timestamp', 'type', 'count', 'kind', 'current_state',
                  'health_status', 'sync_status', 'disk_pressure', 'kubelet', 'memory_pressure',
                  'os', 'ready', 'capacity', 'enrolled', 'status', 'changed', 'event', 'failed',
                  'host', 'job_id', 'play', 'playbook', 'role', 'task', 'elapsed', 'job_status',
                  'launch_type', 'object1', 'object2', 'operation', 'changes', 'stdout',
                  'cluster', 'severity', 'signal_type')
STRATA = ('shadow-verified', 'disagreement', 'unverified', 'quarantined')
MODEL_TIERS = {'granite-2b-cpu': 'generative-micro', 'granite-3-2-8b-instruct': 'generative-macro'}

# Capability-record contract semantics (consumer draft), real-evidence origin.
RECORD_FIELDS = ('schema_version', 'origin', 'record_id', 'profile_id', 'profile_sha256',
                 'task_kind', 'rubric_revision', 'environment', 'sensitivities', 'input_unit',
                 'observed_at', 'expires_at', 'quality', 'load_points', 'preference_rank',
                 'authorizes_execution')
LOAD_POINT_FIELDS = ('concurrency', 'input_size_max', 'response_p95_ms')
SCHEMA_VERSION = 'cascade-capability-record/v1'
ORIGIN = 'cascade-soak-construction-v1'
QUALITY_STATES = ('passed', 'failed', 'unknown')
INPUT_UNITS = ('characters', 'tokens', 'bytes', 'items')
SENSITIVITY_VALUES = ('public', 'private')
# Construction-declared evidence floors, fixed before any per-path computation:
# a signal type needs at least MIN_DUAL_PER_TYPE shadow-verified dual
# comparisons, and a path passes only when every sufficiently evidenced type
# in its scope agrees with the uncompressed reference at >= PASS_RATE.
MIN_DUAL_PER_TYPE = 30
PASS_RATE = 0.95

SECRET_PATTERNS = (re.compile(r'sk-[A-Za-z0-9_-]{16,}'), re.compile(r'(?i)(?:password|token|secret|credential)'
                   r'[^\n]{0,20}(?:[:=]\s*)?[A-Za-z0-9_\-/+=]{16,}'), re.compile(r'sha256~[A-Za-z0-9_-]{16,}'),
                   re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'))
TIMESTAMP = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:\d{2}|Z)$')
SHA256_RE = re.compile(r'^[0-9a-f]{64}$')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                      default=str).encode()).hexdigest()


def _name(value):
    return type(value) is str and bool(value.strip())


def _valid_time(value):
    return isinstance(value, str) and TIMESTAMP.match(value) is not None


def _parse_time(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def scan_for_secrets(text):
    for pattern in SECRET_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            raise ValueError('Potential secret material refused: ' + match.group(0)[:12])


def scan_object_values(value):
    """Scan every decoded string value; secrets live inside values, not in JSON structure."""
    if isinstance(value, str):
        scan_for_secrets(value)
    elif isinstance(value, dict):
        for item in value.values():
            scan_object_values(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            scan_object_values(item)


def _construct(input_event, collector_instance):
    """Build the case or return a specific rejection reason (kept on the provenance side)."""
    if not isinstance(input_event, dict) or input_event.get('event_type') != 'input':
        return None, 'not a classifier input event'
    if not _valid_time(input_event.get('timestamp')) or not _name(collector_instance):
        return None, 'invalid classification time or collector identity'
    signal = input_event.get('signal')
    if not isinstance(signal, dict):
        return None, 'missing signal structure'
    signal_id = signal.get('signal_id') if _name(signal.get('signal_id')) else input_event.get('signal_id')
    if not _name(signal_id) or not _name(signal.get('signal_type')):
        return None, 'missing signal identity or type'
    labels = signal.get('labels')
    domain = labels.get('domain') if isinstance(labels, dict) else None
    if not _name(domain):
        return None, 'missing domain lineage'
    if not isinstance(signal.get('content'), dict):
        return None, 'missing payload content'
    classification_time = input_event['timestamp']
    content = signal['content']
    payload_timestamp = content.get('timestamp')
    payload_timestamp_absent = payload_timestamp is None
    if payload_timestamp is not None:
        if not _valid_time(payload_timestamp):
            return None, 'payload timestamp unparseable'
        if _parse_time(payload_timestamp) > _parse_time(classification_time):
            return None, 'payload timestamp violates the classification-time cut'
    snapshot = {'collector_instance': collector_instance, 'domain': domain,
                'signal_type': signal['signal_type'], 'severity': signal.get('severity'),
                'namespace': signal.get('namespace'), 'cluster': signal.get('cluster'),
                'source': signal.get('source'),
                'content': {field: content[field] for field in CONTENT_FIELDS if field in content},
                'classification_time': classification_time}
    try:
        scan_object_values(snapshot)
    except ValueError:
        return None, 'potential secret material in payload'
    lineage = {'signal_id': str(signal_id), 'signal_hash': input_event.get('signal_hash') or digest(signal),
               'instance': collector_instance, 'domain': domain,
               'classification_time': classification_time}
    return {'input': snapshot, 'lineage': lineage,
            'provenance': {'payload_timestamp_absent': payload_timestamp_absent}}, None


def construct_case(input_event, collector_instance):
    """Build the model-facing case snapshot, enforcing the classification-time cut."""
    case, _ = _construct(input_event, collector_instance)
    return case


def _backend_ok(backend):
    return isinstance(backend, dict) and backend.get('status') == 'ok' and _name(backend.get('label'))


def _positions(comparison):
    positions = {}
    for key in ('semantic', 'generative'):
        backend = comparison.get(key)
        if not isinstance(backend, dict):
            continue
        positions[key] = {'backend': backend.get('backend'), 'label': backend.get('label'),
                          'confidence': backend.get('confidence'),
                          'model_revision': backend.get('model_revision') or ''}
    return positions


def _classifier_paths(input_event, comparison):
    paths = []
    for decision in input_event.get('nano_decisions') or []:
        if isinstance(decision, dict) and _name(decision.get('agent_name')):
            paths.append('builtin-nano:' + decision['agent_name'])
    if isinstance(comparison, dict):
        if _backend_ok(comparison.get('semantic')):
            paths.append('semantic-classifier')
        generative = comparison.get('generative')
        if _backend_ok(generative):
            model = generative.get('model_revision') or ''
            tier = MODEL_TIERS.get(model, 'generative-unattributed')
            paths.append(tier + ':' + model if model else tier)
    return sorted(set(paths))


def construct_reference(input_event, comparison, quarantined_types):
    """Assign stratum and build the reference; classification facts never enter the model-facing side."""
    if not isinstance(input_event, dict) or not isinstance(input_event.get('signal'), dict):
        return None
    signal_type = input_event['signal'].get('signal_type') or ''
    quarantined_types = quarantined_types or {}
    paths = _classifier_paths(input_event, comparison)
    survived = bool(input_event.get('survived_nano'))
    dual = False
    agreement = None
    final_label = None
    positions = {}
    if isinstance(comparison, dict):
        dual = _backend_ok(comparison.get('semantic')) and _backend_ok(comparison.get('generative'))
        final_label = comparison.get('final_label')
        if dual:
            agreement = bool(comparison.get('agreement'))
            positions = _positions(comparison)
    if _name(signal_type) and signal_type in quarantined_types:
        meta = quarantined_types[signal_type] or {}
        reference = {'assessment': 'unknown', 'acceptable_next_actions': ['operator_review', 'abstain'],
                     'material_unknowns': ['soak quarantined this signal type as known-difficult'],
                     'rationale': 'Correct handling is review or abstention, not silent classification.'}
        provenance = {'stratum_basis': 'soak quarantine set', 'classifier_paths': paths,
                      'quarantine': {'agent': meta.get('agent'), 'quarantined_at': meta.get('quarantined_at'),
                                     'reason': meta.get('reason')}}
        if dual:
            provenance['positions'] = positions
            provenance['agreement'] = agreement
            provenance['final_label'] = final_label
        return {'stratum': 'quarantined', 'reference': reference, 'provenance': provenance}
    if dual and agreement:
        generative = comparison['generative']
        reference = {'assessment': generative.get('label'),
                     'acceptable_next_actions': ['accept_reference', 'operator_review'],
                     'material_unknowns': ['dual path is margin/severity gated (low-confidence selection)'],
                     'rationale': 'Retained uncompressed generative classification; the semantic path agreed.'}
        provenance = {'stratum_basis': 'dual-classification agreement', 'classifier_paths': paths,
                      'positions': positions, 'agreement': True, 'final_label': final_label,
                      'agreement_recheck': comparison['semantic'].get('label') == generative.get('label')}
        return {'stratum': 'shadow-verified', 'reference': reference, 'provenance': provenance}
    if dual:
        reference = {'assessment': 'unknown',
                     'acceptable_next_actions': ['owner_adjudication', 'operator_review'],
                     'material_unknowns': ['disputed classification awaits owner adjudication'],
                     'rationale': 'Both positions retained; no reference until the owner adjudicates.'}
        provenance = {'stratum_basis': 'dual-classification disagreement', 'classifier_paths': paths,
                      'positions': positions, 'agreement': False, 'final_label': final_label,
                      'agreement_recheck': comparison['semantic'].get('label') ==
                      comparison['generative'].get('label')}
        return {'stratum': 'disagreement', 'reference': reference, 'provenance': provenance}
    if not survived:
        decisions = input_event.get('nano_decisions') or []
        decision = decisions[-1] if decisions and isinstance(decisions[-1], dict) else {}
        reference = {'assessment': 'unknown', 'acceptable_next_actions': ['operator_review'],
                     'material_unknowns': ['per-signal verification outcome not retained'],
                     'rationale': 'Signal compressed before classification; only aggregate shadow sampling covers it.'}
        provenance = {'stratum_basis': 'nano compression without per-signal verification',
                      'classifier_paths': paths,
                      'compression_decision': {'agent_name': decision.get('agent_name'),
                                               'outcome': decision.get('outcome'),
                                               'classification': decision.get('classification')}}
        return {'stratum': 'unverified', 'reference': reference, 'provenance': provenance}
    label = final_label if _name(final_label) else None
    material_unknowns = ['single-classifier opinion outside the dual-verification path']
    if not isinstance(comparison, dict):
        material_unknowns = ['classification record not retained']
    reference = {'assessment': label or 'unknown', 'acceptable_next_actions': ['operator_review'],
                 'material_unknowns': material_unknowns,
                 'rationale': 'Retained single-backend classification; weaker provenance, never a gate basis.'}
    provenance = {'stratum_basis': 'classified outside the dual-verification path',
                  'classifier_paths': paths}
    if isinstance(comparison, dict):
        provenance['final_label'] = final_label
        provenance['authoritative_backend'] = comparison.get('authoritative_backend')
    return {'stratum': 'unverified', 'reference': reference, 'provenance': provenance}


def measure_type_volumes(comparisons):
    """Shadow-verified dual volumes per signal type, using the soak's own agreement semantics."""
    volumes = {}
    for comparison in sorted(comparisons or [], key=lambda c: (str(c.get('timestamp') or ''),
                                                               str(c.get('signal_id') or ''))):
        if not isinstance(comparison, dict) or not _backend_ok(comparison.get('semantic')) \
                or not _backend_ok(comparison.get('generative')):
            continue
        signal = comparison.get('signal') or {}
        signal_type = signal.get('signal_type')
        if not _name(signal_type):
            continue
        entry = volumes.setdefault(signal_type, {'dual': 0, 'agree': 0})
        entry['dual'] += 1
        if comparison.get('agreement'):
            entry['agree'] += 1
    return volumes


def build_corpus(instance_rows):
    """Join input and comparison events into cases with strata, enforcing signal-identity uniqueness."""
    cases, rejections = [], []
    stats = {'cases': 0, 'strata': {stratum: 0 for stratum in STRATA}, 'domains': {}, 'instances': {},
             'orphaned_comparisons': 0, 'duplicate_comparisons': 0,
             'window_start': None, 'window_end': None}
    for rows in instance_rows:
        instance = rows.get('instance') or 'unknown'
        quarantined = rows.get('quarantined_types') or {}
        sampling = rows.get('sampling') or {}
        generation = rows.get('generation') or ''
        comparisons_by_id = {}
        for comparison in sorted(rows.get('comparisons') or [],
                                 key=lambda c: (str(c.get('timestamp') or ''), str(c.get('signal_id') or ''))):
            signal_id = str(comparison.get('signal_id') or '') if isinstance(comparison, dict) else ''
            if not signal_id:
                continue
            if signal_id in comparisons_by_id:
                stats['duplicate_comparisons'] += 1
                continue
            comparisons_by_id[signal_id] = comparison
        seen = set()
        instance_cases = 0
        for event in sorted(rows.get('inputs') or [],
                            key=lambda e: (str(e.get('timestamp') or ''), str(e.get('signal_id') or ''))):
            signal_id = str(event.get('signal_id') or '') if isinstance(event, dict) else ''
            if not signal_id:
                rejections.append({'instance': instance, 'reason': 'missing signal identity'})
                continue
            if signal_id in seen:
                rejections.append({'instance': instance, 'signal_id': signal_id,
                                   'reason': 'duplicate signal identity'})
                continue
            seen.add(signal_id)
            case, reason = _construct(event, instance)
            if case is None:
                rejections.append({'instance': instance, 'signal_id': signal_id, 'reason': reason})
                continue
            comparison = comparisons_by_id.pop(signal_id, None)
            reference = construct_reference(event, comparison, quarantined)
            if reference is None:
                rejections.append({'instance': instance, 'signal_id': signal_id,
                                   'reason': 'reference construction failure'})
                continue
            case['stratum'] = reference['stratum']
            case['reference'] = reference['reference']
            case['provenance'].update(reference['provenance'])
            if reference['stratum'] == 'unverified':
                case['provenance']['sampling'] = sampling
            case['lineage']['generation'] = generation
            cases.append(case)
            instance_cases += 1
            stats['strata'][reference['stratum']] += 1
            domain = case['lineage']['domain']
            stats['domains'][domain] = stats['domains'].get(domain, 0) + 1
            classification_time = case['lineage']['classification_time']
            if stats['window_start'] is None or classification_time < stats['window_start']:
                stats['window_start'] = classification_time
            if stats['window_end'] is None or classification_time > stats['window_end']:
                stats['window_end'] = classification_time
        stats['orphaned_comparisons'] += len(comparisons_by_id)
        stats['instances'][instance] = {'cases': instance_cases, 'sampling': sampling,
                                        'generation': generation}
    stats['cases'] = len(cases)
    return {'cases': cases, 'rejections': rejections, 'stats': stats}


def split_cohorts(cases, boundary):
    """Source-domain-and-time-disjoint split; the fresh window begins after the development window ends."""
    if not _valid_time(boundary):
        raise ValueError('Invalid cohort boundary')
    boundary_time = _parse_time(boundary)
    development, fresh = [], []
    for case in cases:
        classification_time = case['lineage']['classification_time']
        if not _valid_time(classification_time):
            raise ValueError('Case without a valid classification time')
        if _parse_time(classification_time) < boundary_time:
            development.append(case)
        else:
            fresh.append(case)
    if not development or not fresh:
        raise ValueError('Insufficient cases on both sides of the boundary')
    development_end = max(_parse_time(case['lineage']['classification_time']) for case in development)
    fresh_start = min(_parse_time(case['lineage']['classification_time']) for case in fresh)
    if development_end >= fresh_start:
        raise ValueError('Cohort time overlap')
    shared = ({case['lineage']['domain'] for case in development}
              & {case['lineage']['domain'] for case in fresh})
    if shared:
        raise ValueError('Source-domain overlap across cohorts: ' + sorted(shared)[0])
    return {'development': development, 'fresh': fresh, 'boundary': boundary}


def quality_from_evidence(type_volumes):
    """Quality state from shadow-verified volumes; insufficient volume is never promoted."""
    evidenced = {}
    for signal_type, volumes in (type_volumes or {}).items():
        dual = int(volumes.get('dual') or 0)
        agree = int(volumes.get('agree') or 0)
        if dual >= MIN_DUAL_PER_TYPE:
            evidenced[signal_type] = (dual, agree)
    if not evidenced:
        return 'unknown'
    rates = [agree / dual for dual, agree in evidenced.values()]
    return 'passed' if min(rates) >= PASS_RATE else 'failed'


def _positive_int(value):
    return type(value) is int and value > 0


def verify_contract(record):
    """Validate one record against the consumer contract semantics; empty list means conforming."""
    violations = []
    if not isinstance(record, dict):
        return ['record is not an object']
    keys = set(record)
    missing = set(RECORD_FIELDS) - keys
    unexpected = keys - set(RECORD_FIELDS)
    if missing:
        violations.append('missing fields: ' + ','.join(sorted(missing)))
    if unexpected:
        violations.append('unexpected fields: ' + ','.join(sorted(unexpected)))
    if record.get('schema_version') != SCHEMA_VERSION:
        violations.append('schema_version mismatch')
    if record.get('origin') != ORIGIN:
        violations.append('origin mismatch')
    for field in ('record_id', 'profile_id', 'task_kind', 'rubric_revision', 'environment'):
        if not _name(record.get(field)):
            violations.append(field + ' missing or empty')
    if not isinstance(record.get('profile_sha256'), str) or not SHA256_RE.match(record['profile_sha256']):
        violations.append('profile_sha256 is not a sha256 digest')
    sensitivities = record.get('sensitivities')
    if not isinstance(sensitivities, list) or not sensitivities:
        violations.append('sensitivities missing or empty')
    else:
        if any(value not in SENSITIVITY_VALUES for value in sensitivities):
            violations.append('sensitivities outside allowed values')
        if len(sensitivities) != len(set(sensitivities)):
            violations.append('duplicate sensitivity scope')
    if record.get('input_unit') not in INPUT_UNITS:
        violations.append('input_unit outside allowed values')
    for field in ('observed_at', 'expires_at'):
        if not _valid_time(record.get(field)):
            violations.append(field + ' is not a timezone-qualified time')
    if all(_valid_time(record.get(field)) for field in ('observed_at', 'expires_at')):
        if _parse_time(record['expires_at']) <= _parse_time(record['observed_at']):
            violations.append('qualification interval is empty')
    if record.get('quality') not in QUALITY_STATES:
        violations.append('quality outside allowed states')
    load_points = record.get('load_points')
    if not isinstance(load_points, list):
        violations.append('load_points is not a list')
    else:
        levels = []
        for point in load_points:
            if not isinstance(point, dict) or set(point) != set(LOAD_POINT_FIELDS):
                violations.append('load point field set mismatch')
                continue
            if not all(_positive_int(point[field]) for field in LOAD_POINT_FIELDS):
                violations.append('load point values must be positive integers')
            levels.append(point.get('concurrency'))
        if len(levels) != len(set(levels)):
            violations.append('conflicting load points')
    if type(record.get('preference_rank')) is not int or record['preference_rank'] < 0:
        violations.append('preference_rank must be a non-negative integer')
    if record.get('authorizes_execution') is not False:
        violations.append('authorizes_execution must be false')
    return violations


def verify_record_set(records):
    """Set-level checks mirroring the consumer's duplicate/conflict refusal."""
    problems = []
    for record in records or []:
        problems.extend(verify_contract(record))
    for field in ('record_id', 'profile_id'):
        values = [record.get(field) for record in records or [] if isinstance(record, dict)]
        if len(values) != len(set(values)):
            problems.append('duplicate or conflicting ' + field)
    return problems


def build_capability_record(record_id, profile_id, profile_config, task_kind, rubric_revision,
                            environment, sensitivities, input_unit, observed_at, expires_at,
                            quality_evidence, load_points, preference_rank):
    """Build one record; the quality state is computed from evidence and can never be injected."""
    record = {'schema_version': SCHEMA_VERSION, 'origin': ORIGIN, 'record_id': record_id,
              'profile_id': profile_id, 'profile_sha256': digest(profile_config),
              'task_kind': task_kind, 'rubric_revision': rubric_revision, 'environment': environment,
              'sensitivities': list(sensitivities), 'input_unit': input_unit,
              'observed_at': observed_at, 'expires_at': expires_at,
              'quality': quality_from_evidence((quality_evidence or {}).get('type_volumes')),
              'load_points': [dict(point) for point in load_points or []],
              'preference_rank': preference_rank, 'authorizes_execution': False}
    violations = verify_contract(record)
    if violations:
        raise ValueError('Capability record refused: ' + '; '.join(violations))
    return record


def build_anchor_freeze(proposals, reports, pattern_sets, provenance):
    """Freeze the pending anchor proposals, their supporting reports and the accumulated pattern set."""
    freeze = {'version': VERSION,
              'binding': {'any_anchor_promoted': False,
                          'transfer_comparison_declared_not_run': True,
                          'note': 'Anchors are candidate lessons. Promotion to a governing taxonomy '
                                  'requires an explicit owner decision recorded after the declared '
                                  'transfer comparison (frozen vs withheld, identical inputs).'},
              'proposals': [], 'reports': [], 'pattern_sets': {}, 'provenance': provenance or {}}
    for item in sorted(proposals or [], key=lambda p: (str(p.get('instance')), str(p.get('file')))):
        freeze['proposals'].append({'instance': item.get('instance'), 'file': item.get('file'),
                                    'anchor_sha256': digest(item.get('content')),
                                    'content': item.get('content')})
    for item in sorted(reports or [], key=lambda r: (str(r.get('instance')), str(r.get('file')))):
        freeze['reports'].append({'instance': item.get('instance'), 'file': item.get('file'),
                                  'report_sha256': digest(item.get('content')),
                                  'content': item.get('content')})
    for instance in sorted(pattern_sets or {}):
        freeze['pattern_sets'][instance] = sorted(pattern_sets[instance])
    scan_object_values(freeze)
    freeze['freeze_sha256'] = digest({key: value for key, value in freeze.items()
                                      if key != 'freeze_sha256'})
    return freeze
