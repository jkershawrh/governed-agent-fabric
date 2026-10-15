"""Source-disjoint public preparation; no inference, reference adoption or CLI."""
import hashlib

import public_benchmark as benchmark
import reference_audit
import source_disjoint_sampling_v1 as sampling
from scripts import prepare_public_review_v1 as original

VERSION = 'fabric.public-review-cohorts/v2'
SEED = 'public-review-cohorts-v2'


def prepare(archive, histories, *, exposed_excerpt_hashes, per_label=10, seed=SEED):
    """Prepare provisional references only; a declared study must control access."""
    exposed_hashes = sampling._exclusions(exposed_excerpt_hashes, sampling._hash)
    if not exposed_hashes:
        raise ValueError('Explicit exposed excerpt exclusions required')
    documents, test_titles, source = original._source(archive)
    prior_titles, history_bindings = original._history_sources(histories, documents)
    prior_hashes = set()
    for bundle in histories:
        for case in bundle['cases']:
            excerpt = case.get('input', {}).get('excerpt') if isinstance(case.get('input'), dict) else None
            if not isinstance(excerpt, str) or not excerpt:
                raise ValueError('Missing history excerpt for exclusion')
            prior_hashes.add(hashlib.sha256(excerpt.encode()).hexdigest())
    excluded = test_titles | prior_titles
    excluded_hashes = prior_hashes | exposed_hashes
    candidates, partial = original._candidates(documents, excluded, source)
    groups, metadata, by_identity = [], [], {}
    for category in sorted(benchmark.DEFINITIONS):
        for label in (True, False):
            group = category + ' | ' + ('provisional-positive' if label else 'provisional-negative')
            groups.append(group)
            for identity, case in candidates[category][label]:
                if identity in by_identity:
                    raise ValueError('Duplicate source window identity')
                by_identity[identity] = case
                metadata.append({'identity': identity, 'group': group,
                    'source': case['reference_provenance']['source_document'],
                    'excerpt_sha256': hashlib.sha256(case['input']['excerpt'].encode()).hexdigest()})
    allocation = sampling.select(metadata, groups, per_group=per_label, seed=seed,
                                 excluded_sources=excluded, excluded_hashes=excluded_hashes)
    cohorts = {}
    for name in sampling.COHORTS:
        chosen = []
        for item in allocation['cohorts'][name]:
            case = by_identity[item['identity']]
            identity = benchmark.digest([VERSION, seed, name, item['identity']])[:16]
            chosen.append({'id': 'CUAD-' + identity, **case})
        reference_audit.case_ids(chosen)
        audit_rows = [reference_audit.check_case(case, documents) for case in chosen]
        if any(row['source_alignment'] != 'GREEN' for row in audit_rows):
            raise ValueError('Prepared source alignment failed')
        other_sources = {row['source'] for cohort, rows in allocation['cohorts'].items()
                         if cohort != name for row in rows}
        cohorts[name] = {'schema_version': VERSION, 'cohort': name, **source,
            'case_count': len(chosen),
            'source_document_count': len({c['reference_provenance']['source_document'] for c in chosen}),
            'cases': chosen, 'cases_sha256': benchmark.digest(chosen),
            'excluded_documents': sorted(excluded | other_sources),
            'source_alignment': 'GREEN', 'reference_integrity': 'AMBER', 'audit_rows': audit_rows,
            'authorizes_execution': False,
            'reference_status': 'Provisional annotation-derived strata; independent semantic review pending.'}
    all_cases = [case for cohort in cohorts.values() for case in cohort['cases']]
    reference_audit.case_ids(all_cases)
    blind_seed = benchmark.digest([VERSION, seed, 'blind-order'])
    packet = reference_audit.review_packet(all_cases, seed=blind_seed)
    return {'schema_version': VERSION, **source, 'seed': seed, 'per_label': per_label,
        'planned_cases': len(all_cases), 'excluded_test_documents': sorted(test_titles),
        'excluded_history_documents': sorted(prior_titles), 'history_cases_sha256': history_bindings,
        'excluded_excerpt_count': len(excluded_hashes),
        'exposed_excerpt_sha256': benchmark.digest(sorted(exposed_hashes)),
        'partial_windows_excluded': partial, 'metadata_allocation': allocation,
        'cohorts': cohorts, 'review_packet': packet, 'model_calls': 0, 'authorizes_execution': False,
        'scope': 'Provisional source-disjoint public references. Source alignment and annotation strata '
                 'do not establish semantic truth, model quality or production eligibility. '
                 'Public pretraining exposure and uses outside retained history remain unknown.'}
