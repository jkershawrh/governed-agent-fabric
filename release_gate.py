"""Advisory release aggregation of a previously verified matrix.

Not an authorization service or evidence verifier. The upstream matrix producer
must validate artifact hashes, source binding, timestamps and observations.
A GREEN result never grants execution or routing permission.
"""
from datetime import datetime


def evaluate_release(contract, matrix, now, max_age_seconds=3600):
    required = contract.get('required_gates', [])
    blockers = []
    colors = []
    def block(color, reason, gate_id=None):
        colors.append(color)
        blockers.append({'gate_id': gate_id, 'color': color, 'reason': reason})
    ids = [g.get('id') for g in required]
    if not ids or any(not g.get('id') or not g.get('scope') for g in required) or len(ids) != len(set(ids)):
        block('AMBER', 'empty, incomplete or duplicate release requirements')
    grouped = {}
    for row in matrix.get('rows', []):
        grouped.setdefault(row.get('gate_id'), []).append(row)
    for gate in required:
        rows = grouped.get(gate.get('id'), [])
        if len(rows) != 1:
            block('AMBER', 'missing or duplicate gate evidence', gate.get('id'))
            continue
        row = rows[0]
        if row.get('scope') != gate.get('scope'):
            block('AMBER', 'gate evidence scope mismatch', gate['id'])
        elif row.get('color') == 'RED':
            block('RED', row.get('reason', 'required gate failed'), gate['id'])
        elif row.get('color') != 'GREEN':
            block('AMBER', row.get('reason', 'gate is incomplete or unknown'), gate['id'])
    try:
        def stamp(s):
            d = datetime.fromisoformat(s.replace('Z', '+00:00'))
            if d.tzinfo is None:
                raise ValueError('timezone required')
            return d
        age = (stamp(now) - stamp(matrix['generated_at'])).total_seconds()
        if not 0 <= age <= max_age_seconds:
            block('AMBER', 'matrix is stale or future-dated')
    except (ValueError, TypeError, KeyError, AttributeError):
        block('AMBER', 'matrix timestamp is invalid')
    color = 'RED' if 'RED' in colors else 'AMBER' if colors else 'GREEN'
    return {'schema_version': 'folsom.release-decision/v1', 'release_id': contract.get('id'),
            'color': color, 'ready': color == 'GREEN', 'blockers': blockers,
            'authorizes_execution': False,
            'scope': 'local-advisory-release-aggregation',
            'boundary': 'Consumes an upstream-verified matrix; does not prove evidence truth, grant authority, or deploy anything.'}
