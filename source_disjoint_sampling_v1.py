"""Deterministic complete metadata allocation with globally disjoint sources."""
from collections import deque
import hashlib
import json
import re

VERSION = 'fabric.source-disjoint-sampling/v1'
COHORTS = ('qualification', 'confirmation')
FIELDS = {'identity', 'group', 'source', 'excerpt_sha256'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _name(value):
    return type(value) is str and bool(value.strip())


def _hash(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def _exclusions(values, predicate):
    if not isinstance(values, (list, tuple, set, frozenset)) or any(not predicate(v) for v in values):
        raise ValueError('Invalid exclusion metadata')
    return set(values)


def _rank(seed, domain, values):
    return digest([VERSION, seed, domain, values])


def _complete_matching(slots, neighbors):
    """Iterative augmenting paths; a failed slot cannot be hidden or dropped."""
    matched = {}
    for initial in slots:
        queue = deque([initial])
        parents = {initial: None}
        seen_sources = set()
        endpoint = None
        while queue and endpoint is None:
            slot = queue.popleft()
            for source in neighbors[slot]:
                if source in seen_sources:
                    continue
                seen_sources.add(source)
                if source not in matched:
                    endpoint = (slot, source)
                    break
                occupant = matched[source]
                if occupant not in parents:
                    parents[occupant] = (slot, source)
                    queue.append(occupant)
        if endpoint is None:
            raise ValueError('Insufficient source capacity under the declared ownership rule')
        slot, source = endpoint
        while True:
            matched[source] = slot
            if parents[slot] is None:
                break
            slot, source = parents[slot]
    return {slot: source for source, slot in matched.items()}


def select(rows, groups, *, per_group, seed, excluded_sources=(), excluded_hashes=()):
    """Select complete metadata cohorts; caller controls source and reference audits."""
    if type(per_group) is not int or not 1 <= per_group <= 100:
        raise ValueError('Demand must be an integer from one through one hundred')
    if not _name(seed) or len(seed) > 128:
        raise ValueError('Invalid sampling seed')
    if (not isinstance(groups, (list, tuple)) or not groups
            or any(not _name(g) for g in groups) or len(set(groups)) != len(groups)):
        raise ValueError('Complete unique group declarations required')
    groups = sorted(groups)
    if not isinstance(rows, list):
        raise ValueError('Candidate metadata must be a list')
    identities = set()
    for row in rows:
        if (type(row) is not dict or set(row) != FIELDS
                or any(not _name(row[k]) for k in ('identity', 'group', 'source'))
                or row['group'] not in groups or not _hash(row['excerpt_sha256'])):
            raise ValueError('Invalid candidate metadata')
        if row['identity'] in identities:
            raise ValueError('Duplicate candidate identity')
        identities.add(row['identity'])
    excluded_sources = _exclusions(excluded_sources, _name)
    excluded_hashes = _exclusions(excluded_hashes, _hash)
    allowed = [r for r in rows if r['source'] not in excluded_sources
               and r['excerpt_sha256'] not in excluded_hashes]
    owners = {}
    for row in allowed:
        excerpt_hash, source = row['excerpt_sha256'], row['source']
        owners[excerpt_hash] = min(source, owners.get(excerpt_hash, source))
    eligible = [r for r in allowed if owners[r['excerpt_sha256']] == r['source']]
    windows = {group: {} for group in groups}
    for row in eligible:
        windows[row['group']].setdefault(row['source'], []).append(row)
    slots = [(cohort, group, index) for cohort in COHORTS
             for group in groups for index in range(per_group)]
    ordered = sorted(slots, key=lambda s: (_rank(seed, 'slot', s), s))
    neighbors = {slot: sorted(windows[slot[1]],
                 key=lambda source: (_rank(seed, 'source', [slot, source]), source)) for slot in slots}
    matched = _complete_matching(ordered, neighbors)
    cohorts = {cohort: [] for cohort in COHORTS}
    for slot in slots:
        candidates = windows[slot[1]][matched[slot]]
        chosen = min(candidates, key=lambda r: (_rank(seed, 'window', [slot, r['identity']]), r['identity']))
        cohorts[slot[0]].append(dict(chosen))
    selected = [row for cohort in COHORTS for row in cohorts[cohort]]
    if (len(selected) != len(slots) or len({r['source'] for r in selected}) != len(slots)
            or len({r['excerpt_sha256'] for r in selected}) != len(slots)):
        raise RuntimeError('Complete allocation invariants failed')
    return {'schema_version': VERSION, 'seed': seed, 'groups': groups, 'per_group_per_cohort': per_group,
            'cohorts': cohorts, 'planned_cases': len(slots),
            'input_sha256': digest(sorted(rows, key=lambda r: r['identity'])),
            'excluded_sources_sha256': digest(sorted(excluded_sources)),
            'excluded_hashes_sha256': digest(sorted(excluded_hashes)),
            'selection_sha256': digest(cohorts), 'input_metadata_rows': len(rows),
            'rows_removed_by_exclusion': len(rows) - len(allowed),
            'rows_removed_by_ownership': len(allowed) - len(eligible),
            'eligible_source_counts': {g: len(windows[g]) for g in groups},
            'model_calls': 0, 'authorizes_execution': False}
