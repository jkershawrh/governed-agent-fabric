"""Operational reference construction v1: detection-time-cut cases and stratum references.

Implements the declared operational reference construction protocol over row dictionaries
supplied by read-only extraction from the StarGate stores. The module never touches a
database itself: callers pass plain rows, keeping every rule testable and deterministic.
Model-facing inputs contain only whitelisted fields whose timestamps are no later than
the case detection time; resolution facts, root causes and remediation details remain on
the reference side only. No authority, no export, no infallibility claim.
"""
import json
import re


INPUT_FIELDS = ('source_system', 'source_instance', 'source_event_id', 'evidence_hash', 'outcome', 'state',
                'job_id', 'task', 'play', 'role', 'guid', 'catalog_item', 'stage', 'action', 'provider',
                'cluster', 'failure_class', 'normalized_error', 'occurred_at', 'first_seen_at', 'last_seen_at',
                'run_id', 'stage_id', 'evaluated_at', 'lab_code')
RESOLUTION_TYPES_DISPOSAL = {'self_resolved', 'namespace_recycled', 'incident_acknowledged'}
SECRET_PATTERNS = (re.compile(r'sk-[A-Za-z0-9_-]{16,}'), re.compile(r'(?i)(?:password|token|secret|credential)'
                   r'[^\n]{0,20}(?:[:=]\s*)?[A-Za-z0-9_\-/+=]{16,}'), re.compile(r'sha256~[A-Za-z0-9_-]{16,}'),
                   re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'))
TIMESTAMP = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:\d{2}|Z)$')


def _valid_time(value):
    return isinstance(value, str) and TIMESTAMP.match(value) is not None


def scan_for_secrets(text):
    for pattern in SECRET_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            raise ValueError('Potential secret material refused: ' + match.group(0)[:12])


def construct_case(evaluation_row, source_rows, detection_time):
    """Build the model-facing case snapshot, enforcing the detection-time cut."""
    if not _valid_time(detection_time) or not source_rows:
        return None
    detection = detection_time
    joined = [row for row in source_rows if _valid_time(row.get('occurred_at')) and row['occurred_at'] <= detection]
    if not joined:
        return None
    snapshot = {field: evaluation_row.get(field) for field in INPUT_FIELDS if field in evaluation_row}
    snapshot['evidence_events'] = []
    for row in sorted(joined, key=lambda r: (r['occurred_at'], r.get('id') or 0)):
        event = {field: row.get(field) for field in INPUT_FIELDS if field in row}
        snapshot['evidence_events'].append(event)
    snapshot['detection_time'] = detection
    try:
        scan_for_secrets(json.dumps(snapshot))
    except ValueError:
        return None
    return {'input': snapshot, 'lineage': {'evaluation_id': evaluation_row['id'], 'lab_code': evaluation_row['lab_code'],
            'detected_at': detection, 'failure_class': evaluation_row.get('failure_class')}}


def construct_reference(investigation_row, resolution_row):
    """Assign stratum and build the reference; resolution facts never enter the model-facing side."""
    if investigation_row is not None and (investigation_row.get('status') != 'complete' or investigation_row.get('error')):
        return None
    analysis_only = investigation_row is None or not (isinstance(investigation_row.get('root_cause'), str)
                                                      and len(investigation_row['root_cause']) > 10)
    root_cause = None if analysis_only else investigation_row['root_cause']
    if resolution_row is None or (resolution_row.get('detected_at') is None and resolution_row.get('resolved_at') is None):
        stratum = 'unresolved'
        provenance = {'investigation_id': investigation_row['id'] if investigation_row else None,
                      'note': 'analysis-only' if investigation_row else 'no investigation'}
        reference = {'assessment': 'unknown',
                     'critical_evidence_ids': [str((investigation_row or {}).get('job_id') or '')],
                     'acceptable_next_actions': ['operator_review', 'request_missing_evidence'],
                     'material_unknowns': ['resolution not verified'],
                     'rationale': 'No verified resolution exists for this failure lineage.'}
    else:
        disposal = resolution_row.get('resolution_type') in RESOLUTION_TYPES_DISPOSAL
        corroborated = (root_cause is not None and not disposal
                        and resolution_row.get('lab_code') == investigation_row.get('lab_code'))
        stratum = 'corroborated' if corroborated else 'resolution-verified'
        note = 'disposal resolution; cause not verified' if disposal else (
            'root cause agrees with non-disposal resolution' if corroborated else 'resolution without root-cause agreement')
        provenance = {'investigation_id': investigation_row['id'], 'resolution_id': resolution_row['id'],
                      'resolution_action': resolution_row.get('resolution_action'),
                      'resolution_type': resolution_row.get('resolution_type'), 'note': note}
        reference = {'assessment': investigation_row.get('failure_class') or 'unknown',
                     'critical_evidence_ids': [str(investigation_row.get('job_id') or '')],
                     'acceptable_next_actions': ['operator_review', 'request_missing_evidence']
                     if disposal else [investigation_row.get('remediation_suggestion') or 'operator_review',
                                       'operator_review'],
                     'material_unknowns': [] if corroborated else ['corroboration incomplete'],
                     'rationale': root_cause or 'Verified resolution without structured root cause.'}
    return {'stratum': stratum, 'provenance': provenance, 'reference': reference}


def build_corpuses(rows):
    """Join evaluations, source events, investigations and resolutions into cases and references."""
    evaluations = rows.get('evaluations') or []
    events = rows.get('source_events') or []
    investigations = rows.get('investigations') or []
    resolutions = rows.get('resolutions') or []
    events_by_key = {}
    for row in events:
        events_by_key.setdefault(row.get('id'), []).append(row)
        events_by_key.setdefault(row.get('job_id'), []).append(row)
    investigations_by_lab = {}
    for row in investigations:
        investigations_by_lab.setdefault(row.get('lab_code'), []).append(row)
    resolutions_by_lab = {}
    for row in resolutions:
        resolutions_by_lab.setdefault(row.get('lab_code'), []).append(row)
    cases, references, rejections = [], {}, []
    seen_incidents = set()
    for evaluation_row in evaluations:
        lineage = evaluation_row.get('id')
        incident = evaluation_row.get('source_event_id')
        if lineage in references or (incident is not None and incident in seen_incidents):
            rejections.append({'evaluation_id': lineage, 'reason': 'duplicate lineage'})
            continue
        if incident is not None:
            seen_incidents.add(incident)
        job_events = events_by_key.get(evaluation_row.get('source_event_id'), [])
        case = construct_case(evaluation_row, job_events, evaluation_row.get('evaluated_at'))
        if case is None:
            rejections.append({'evaluation_id': lineage, 'reason': 'detection-time cut or join failure'})
            continue
        lab = evaluation_row.get('lab_code')
        investigation = next((i for i in investigations_by_lab.get(lab, [])
                              if i.get('failure_class') == evaluation_row.get('failure_class')), None)
        resolution = next((r for r in resolutions_by_lab.get(lab, [])
                           if r.get('failure_class') == evaluation_row.get('failure_class')), None)
        reference = construct_reference(investigation, resolution)
        if reference is None:
            rejections.append({'evaluation_id': lineage, 'reason': 'unusable investigation'})
            continue
        cases.append(case)
        references[lineage] = reference
    return {'cases': cases, 'references': references, 'rejections': rejections}


def split_cohorts(corpus, development_days):
    """Incident-and-time-disjoint split: development takes the earliest complete days."""
    ordered = sorted(corpus['cases'], key=lambda c: (c['lineage']['detected_at'], c['lineage']['evaluation_id']))
    days = sorted({case['lineage']['detected_at'][:10] for case in ordered})
    if len(days) <= development_days:
        raise ValueError('Insufficient time-disjoint days for a fresh cohort')
    boundary = days[development_days]
    development = [case for case in ordered if case['lineage']['detected_at'][:10] < boundary]
    fresh = [case for case in ordered if case['lineage']['detected_at'][:10] >= boundary]
    shared = ({c['lineage']['lab_code'] for c in development} & {c['lineage']['lab_code'] for c in fresh})
    if shared:
        raise ValueError('Incident overlap between cohorts: ' + sorted(shared)[0])
    return {'development': development, 'fresh': fresh, 'boundary_date': boundary}
