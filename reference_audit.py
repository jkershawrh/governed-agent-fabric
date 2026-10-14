"""Audit pinned CUAD reference construction without asserting semantic truth."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

import public_benchmark

VERSION = 'fabric.public-reference-audit/v1'


def case_ids(cases):
    if not isinstance(cases, list) or not cases:
        raise ValueError('A nonempty case list is required')
    ids = [case.get('id') if isinstance(case, dict) else None for case in cases]
    if any(not isinstance(value, str) or not value.strip() for value in ids) or len(ids) != len(set(ids)):
        raise ValueError('Missing or duplicate case identity')
    return ids


def source_data(archive):
    path = Path(archive)
    verified_bytes = path.read_bytes()
    archive_hash = hashlib.sha256(verified_bytes).hexdigest()
    if archive_hash != public_benchmark.ARCHIVE_SHA256:
        raise ValueError('Untrusted public benchmark archive')
    with zipfile.ZipFile(io.BytesIO(verified_bytes)) as source:
        raw = source.read('test.json')
    documents = json.loads(raw)['data']
    titles = [document['title'] for document in documents]
    if len(titles) != len(set(titles)):
        raise ValueError('Ambiguous source document identities')
    return {doc['title']: doc for doc in documents}, archive_hash, hashlib.sha256(raw).hexdigest()


def check_case(case, documents):
    row = {'case_id': case['id'], 'input_sha256': public_benchmark.digest(case.get('input')),
        'reference_sha256': public_benchmark.digest(case.get('reference')),
        'source_alignment': 'RED', 'reference_integrity': 'RED',
        'review_flags': [], 'issues': [], 'authorizes_execution': False}

    def require(condition, reason):
        if not condition:
            raise ValueError(reason)

    try:
        require(public_benchmark.valid_reference(case), 'invalid-reference-contract')
        data = case['input']
        require(isinstance(data, dict) and set(data) == {'category', 'excerpt'}, 'invalid-workload-input')
        require(data['category'] in public_benchmark.DEFINITIONS and isinstance(data['excerpt'], str)
                and 1 <= len(data['excerpt']) <= 1800, 'invalid-workload-input')
        provenance = case['reference_provenance']
        start, end = provenance['source_start'], provenance['source_end']
        require(type(start) is int and type(end) is int and 0 <= start < end, 'invalid-window-offsets')
        document = documents.get(provenance['source_document'])
        require(document is not None, 'missing-source-document')
        question_id = provenance.get('question_id')
        require(question_id == document['title']+'__'+data['category'], 'question-category-mismatch')
        matches = [(paragraph, question) for paragraph in document['paragraphs']
            for question in paragraph['qas'] if question['id'] == question_id]
        require(len(matches) == 1, 'missing-or-ambiguous-source-question')
        paragraph, question = matches[0]
        text = paragraph['context']
        require(end <= len(text) and text[start:end] == data['excerpt'], 'excerpt-source-mismatch')
        answers = question['answers']
        require(isinstance(answers, list), 'invalid-source-annotations')
        for answer in answers:
            require(isinstance(answer, dict) and type(answer.get('answer_start')) is int
                    and answer['answer_start'] >= 0 and isinstance(answer.get('text'), str)
                    and bool(answer['text']), 'invalid-source-annotations')
            offset, answer_text = answer['answer_start'], answer['text']
            require(text[offset:offset+len(answer_text)] == answer_text, 'source-annotation-text-mismatch')
        overlaps = [answer for answer in answers
            if answer['answer_start'] < end and answer['answer_start']+len(answer['text']) > start]
        full = [answer for answer in overlaps
            if start <= answer['answer_start'] and answer['answer_start']+len(answer['text']) <= end]
        require(len(overlaps) == len(full), 'partial-annotation-overlap')
        # Canonical JSON equality distinguishes booleans from integer offsets.
        require(public_benchmark.digest(provenance.get('original_answers')) == public_benchmark.digest(full),
                'recorded-annotations-mismatch')
        require(case['reference']['relevant'] is bool(full), 'derived-label-mismatch')
        if full and all(len(answer['text'].split()) < 4 for answer in full):
            row['review_flags'].append('short-answer-only-positive')
        row.update(source_alignment='GREEN', reference_integrity='AMBER',
            source_document=document['title'], source_start=start, source_end=end,
            question_id=question_id, contained_annotation_count=len(full))
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        row['issues'].append(str(error) if isinstance(error, ValueError) else 'malformed-case-or-source')
    return row


def audit(cases, archive):
    case_ids(cases)
    documents, archive_hash, test_hash = source_data(archive)
    rows = [check_case(case, documents) for case in cases]
    structural = 'RED' if any(row['source_alignment'] == 'RED' for row in rows) else 'GREEN'
    return {'schema_version': VERSION, 'at': datetime.now(timezone.utc).isoformat(),
        'planned_cases': len(cases), 'cases_sha256': public_benchmark.digest(cases),
        'archive_sha256': archive_hash, 'source_test_json_sha256': test_hash,
        'source_alignment': structural, 'reference_integrity': 'RED' if structural == 'RED' else 'AMBER',
        'cases': rows, 'model_calls': 0, 'authorizes_execution': False,
        'scope': 'Pinned source and annotation-rule audit only. Semantic reference review remains unperformed; hashes do not establish truth or reviewer independence.'}


def review_packet(cases, *, seed='public-reference-review-v1'):
    case_ids(cases)
    if not isinstance(seed, str) or not 1 <= len(seed) <= 128:
        raise ValueError('Invalid review ordering seed')
    rows = []
    for case in cases:
        data = case.get('input')
        if (not isinstance(data, dict) or set(data) != {'category', 'excerpt'}
                or data['category'] not in public_benchmark.DEFINITIONS
                or not isinstance(data['excerpt'], str) or not 1 <= len(data['excerpt']) <= 1800):
            raise ValueError('Invalid review input')
        rows.append({'case_id': case['id'], 'category': data['category'],
            'definition': public_benchmark.DEFINITIONS[data['category']],
            'excerpt': data['excerpt'], 'input_sha256': public_benchmark.digest(data)})
    rows.sort(key=lambda row: hashlib.sha256((seed+':'+row['case_id']).encode()).hexdigest())
    return {'schema_version': 'fabric.public-reference-review-packet/v1', 'ordering_seed': seed,
        'cases': rows, 'packet_sha256': public_benchmark.digest(rows), 'authorizes_execution': False,
        'instructions': 'For each excerpt, assess only the stated task definition. Record relevant true/false or unresolved, an exact supporting quote or absence rationale, and reviewer provenance. Do not inspect frozen labels, candidate outputs, or the audit findings while assessing. This packet contains no completed review.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--cases', type=Path, nargs='+', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    cases = []
    for path in args.cases:
        bundle = json.loads(path.read_text())
        if bundle['cases_sha256'] != public_benchmark.digest(bundle['cases']):
            raise ValueError('Case file digest mismatch')
        cases.extend(bundle['cases'])
    report = audit(cases, args.archive)
    packet = review_packet(cases)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    for name, content in [('report.json', report), ('review-packet.json', packet)]:
        (args.output_dir/name).write_text(json.dumps(content, indent=2)+'\n')
    print(json.dumps({key: report[key] for key in ('planned_cases', 'source_alignment', 'reference_integrity', 'model_calls')}))
    return 2 if report['source_alignment'] == 'RED' else 3


if __name__ == '__main__':raise SystemExit(main())
