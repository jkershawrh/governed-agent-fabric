"""Validate all-case blinded review evidence without adopting or regrading labels."""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import re

import public_benchmark as benchmark
from reference_audit import case_ids

REVIEW_VERSION = 'fabric.public-reference-review/v1'
VERSION = 'fabric.public-reference-intake/v1'
ROW_FIELDS = {'case_id', 'input_sha256', 'relevant', 'status', 'supporting_quote',
              'start', 'end', 'rationale', 'ambiguity_note'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def sha256(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def assess(cases, packets, review):
    """All rows must bind; a disagreement is a dispute, not a label correction.

    Inputs are already prepared source cases and review packets. Their existing
    source audit remains separate. Declared reviewer isolation is not attested.
    """
    ids = case_ids(cases)
    by_id = dict(zip(ids, cases))
    require(isinstance(packets, list) and bool(packets), 'Missing review packets')
    packet_cases, packet_hashes = {}, []
    for packet in packets:
        require(isinstance(packet, dict)
                and packet.get('schema_version') == 'fabric.public-reference-review-packet/v1'
                and isinstance(packet.get('cases'), list) and bool(packet['cases']), 'Invalid packet')
        require(packet.get('packet_sha256') == benchmark.digest(packet['cases']), 'Packet digest mismatch')
        packet_hashes.append(packet['packet_sha256'])
        for row in packet['cases']:
            require(isinstance(row, dict)
                    and set(row) == {'case_id', 'category', 'definition', 'excerpt', 'input_sha256'},
                    'Invalid blinded packet fields')
            name = row['case_id']
            require(nonempty(name) and name in by_id and name not in packet_cases,
                    'Unknown or duplicate packet case')
            case = by_id[name]
            data, ref = case.get('input'), case.get('reference')
            require(isinstance(data, dict) and set(data) == {'category', 'excerpt'}
                    and isinstance(data['category'], str) and data['category'] in benchmark.DEFINITIONS
                    and isinstance(data['excerpt'], str) and 1 <= len(data['excerpt']) <= 1800,
                    'Invalid workload input')
            require(row['category'] == data['category'] and row['excerpt'] == data['excerpt']
                    and row['definition'] == benchmark.DEFINITIONS[data['category']]
                    and row['input_sha256'] == benchmark.digest(data), 'Packet input or definition mismatch')
            require(isinstance(ref, dict) and set(ref) == {'relevant'} and type(ref['relevant']) is bool
                    and case.get('reference_sha256') == benchmark.digest(ref), 'Invalid provisional reference')
            packet_cases[name] = row
    require(set(packet_cases) == set(ids), 'Incomplete review packets')
    fields = {'schema_version', 'raw_submission_sha256', 'completed_at', 'reviewer', 'packet_sha256', 'cases'}
    require(isinstance(review, dict) and set(review) == fields
            and review['schema_version'] == REVIEW_VERSION, 'Invalid review contract')
    require(sha256(review['raw_submission_sha256']), 'Invalid raw submission binding')
    require(review['packet_sha256'] == packet_hashes, 'Review packet binding mismatch')
    try:
        at = datetime.fromisoformat(review['completed_at'].replace('Z', '+00:00'))
        require(at.utcoffset() is not None, 'Review completion requires timezone')
    except (ValueError, TypeError, AttributeError):
        raise ValueError('Invalid review completion time') from None
    reviewer = review['reviewer']
    require(isinstance(reviewer, dict)
            and set(reviewer) == {'id', 'method', 'context', 'prior_labels_accessed', 'candidate_results_accessed'}
            and nonempty(reviewer['id']) and reviewer['method'] == 'model-based'
            and reviewer['context'] == 'independent-context'
            and reviewer['prior_labels_accessed'] is False and reviewer['candidate_results_accessed'] is False,
            'Independent-context reviewer declaration required')
    rows = review['cases']
    require(isinstance(rows, list) and len(rows) == len(ids), 'Review denominator mismatch')
    decisions = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == ROW_FIELDS, 'Invalid review row fields')
        name = row['case_id']
        require(nonempty(name) and name in by_id and name not in decisions,
                'Unknown or duplicate reviewed case')
        require(row['input_sha256'] == packet_cases[name]['input_sha256'], 'Review input mismatch')
        require(nonempty(row['rationale']) and (row['ambiguity_note'] is None
                or nonempty(row['ambiguity_note'])), 'Review rationale required')
        require((row['status'] == 'resolved' and type(row['relevant']) is bool)
                or (row['status'] == 'unresolved' and row['relevant'] is None), 'Invalid decision/status')
        quote, start, end = row['supporting_quote'], row['start'], row['end']
        if quote is None:
            require(start is None and end is None and row['relevant'] is not True,
                    'Positive decision requires exact supporting quote')
        else:
            text = by_id[name]['input']['excerpt']
            require(nonempty(quote) and type(start) is int and type(end) is int
                    and 0 <= start < end <= len(text) and text[start:end] == quote, 'Quote/offset mismatch')
        decisions[name] = row
    require(set(decisions) == set(ids), 'Incomplete review')
    result = []
    for case in cases:
        row = decisions[case['id']]
        disposition = ('unresolved' if row['status'] == 'unresolved' else 'agreement'
                       if row['relevant'] is case['reference']['relevant'] else 'disputed')
        result.append({'case_id': case['id'], 'input_sha256': row['input_sha256'],
            'provisional_reference': deepcopy(case['reference']), 'review': deepcopy(row),
            'disposition': disposition, 'reference_integrity': 'AMBER'})
    counts = Counter(row['disposition'] for row in result)
    return {'schema_version': VERSION, 'planned_cases': len(cases),
        'cases_sha256': benchmark.digest(cases), 'review_sha256': benchmark.digest(review),
        'raw_submission_sha256': review['raw_submission_sha256'], 'packet_sha256': packet_hashes,
        'reviewer': deepcopy(reviewer), 'completed_at': review['completed_at'],
        'intake_integrity': 'GREEN', 'reference_integrity': 'AMBER',
        'counts': {key: counts[key] for key in ('agreement', 'disputed', 'unresolved')},
        'cases': result, 'reference_adopted': False, 'authorizes_execution': False,
        'scope': 'Model-based, field-blinded review intake only. Source alignment, semantic truth and '
                 'reviewer independence are not established by this validator. No reference adoption, '
                 'historical regrading, model qualification or production authority.'}
