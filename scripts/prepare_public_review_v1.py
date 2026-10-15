"""Prepare source-disjoint public review cohorts; never infer or qualify labels."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

import public_benchmark as benchmark
import reference_audit


VERSION = 'fabric.public-review-cohorts/v1'
SEED = 'public-review-cohorts-v1'
COHORTS = ('qualification', 'confirmation')


def _source(archive):
    verified = Path(archive).read_bytes()
    archive_hash = hashlib.sha256(verified).hexdigest()
    if archive_hash != benchmark.ARCHIVE_SHA256:
        raise ValueError('Untrusted public archive')
    with zipfile.ZipFile(io.BytesIO(verified)) as source:
        full_bytes, test_bytes = source.read('CUADv1.json'), source.read('test.json')
    full, test = json.loads(full_bytes)['data'], json.loads(test_bytes)['data']
    for documents in (full, test):
        titles = [d['title'] for d in documents]
        if any(not isinstance(t, str) or not t for t in titles) or len(titles) != len(set(titles)):
            raise ValueError('Missing or duplicate source document identity')
    full_map = {d['title']: d for d in full}
    test_titles = {d['title'] for d in test}
    if not test_titles or not test_titles <= set(full_map):
        raise ValueError('Test sources missing from full corpus')
    return full_map, test_titles, {'archive_sha256': archive_hash,
        'source_member': 'CUADv1.json', 'source_member_sha256': hashlib.sha256(full_bytes).hexdigest(),
        'test_member_sha256': hashlib.sha256(test_bytes).hexdigest()}


def _history_sources(histories, documents):
    if not isinstance(histories, list) or not histories:
        raise ValueError('Retained history bundles required')
    excluded, bindings = set(), []
    for history in histories:
        if (not isinstance(history, dict) or not isinstance(history.get('cases'), list)
                or not history['cases'] or history.get('cases_sha256') != benchmark.digest(history['cases'])):
            raise ValueError('Invalid history bundle binding')
        reference_audit.case_ids(history['cases'])
        for case in history['cases']:
            title = case.get('reference_provenance', {}).get('source_document')
            if not isinstance(title, str) or title not in documents:
                raise ValueError('Unknown history source identity')
            excluded.add(title)
        bindings.append(history['cases_sha256'])
    return excluded, bindings


def _candidates(documents, excluded, source):
    candidates = {category: {True: [], False: []} for category in benchmark.DEFINITIONS}
    partial = 0
    for title, document in documents.items():
        for paragraph_index, paragraph in enumerate(document['paragraphs']):
            text = paragraph['context']
            if not isinstance(text, str) or not text:
                raise ValueError('Invalid source text')
            for category in benchmark.DEFINITIONS:
                questions = [q for q in paragraph['qas'] if q['id'] == title + '__' + category]
                if len(questions) != 1:
                    raise ValueError('Missing or ambiguous source annotation group')
                answers = questions[0]['answers']
                if not isinstance(answers, list):
                    raise ValueError('Invalid source annotations')
                for answer in answers:
                    if (not isinstance(answer, dict) or type(answer.get('answer_start')) is not int
                            or answer['answer_start'] < 0 or not isinstance(answer.get('text'), str)
                            or not answer['text']
                            or text[answer['answer_start']:answer['answer_start'] + len(answer['text'])] != answer['text']):
                        raise ValueError('Invalid source annotation offset/text')
                if title in excluded:
                    continue
                for start in range(0, len(text), 1800):
                    end = min(start + 1800, len(text))
                    overlap = [a for a in answers if a['answer_start'] < end
                               and a['answer_start'] + len(a['text']) > start]
                    full = [a for a in overlap if start <= a['answer_start']
                            and a['answer_start'] + len(a['text']) <= end]
                    if len(overlap) != len(full):
                        partial += 1
                        continue
                    identity = title + ':' + str(paragraph_index) + ':' + category + ':' + str(start)
                    provisional = {'relevant': bool(full)}
                    case = {'origin': 'actual-exposed', 'input': {'category': category, 'excerpt': text[start:end]},
                        'reference': provisional, 'reference_sha256': benchmark.digest(provisional),
                        'reference_provenance': {'dataset': 'CUAD-v1',
                            'archive_sha256': source['archive_sha256'], 'source_member': source['source_member'],
                            'source_member_sha256': source['source_member_sha256'], 'source_document': title,
                            'source_start': start, 'source_end': end, 'question_id': questions[0]['id'],
                            'original_answers': full}}
                    candidates[category][bool(full)].append((identity, case))
    return candidates, partial


def prepare(archive, histories, *, per_label=10, seed=SEED):
    """Deterministic preparation; provisional annotation strata are not truth."""
    if (type(per_label) is not int or not 1 <= per_label <= 100
            or not isinstance(seed, str) or not 1 <= len(seed) <= 128):
        raise ValueError('Invalid cohort selection parameters')
    documents, test_titles, source = _source(archive)
    prior_titles, history_bindings = _history_sources(histories, documents)
    initial_excluded = test_titles | prior_titles
    candidates, partial = _candidates(documents, initial_excluded, source)
    excluded = set(initial_excluded)
    cohorts = {}
    for name in COHORTS:
        prefix = seed + ':' + name + ':'
        chosen, counts = [], {}
        for category in benchmark.DEFINITIONS:
            used_in_category, counts[category] = set(), {}
            for label in (True, False):
                available = [(identity, case) for identity, case in candidates[category][label]
                             if case['reference_provenance']['source_document'] not in excluded
                             and case['reference_provenance']['source_document'] not in used_in_category]
                counts[category][str(label)] = {'windows': len(available), 'documents': len({
                    case['reference_provenance']['source_document'] for _, case in available})}
                ordered = sorted((hashlib.sha256((prefix + identity).encode()).hexdigest(), identity, case)
                                 for identity, case in available)
                selected_count = 0
                for key, identity, case in ordered:
                    title = case['reference_provenance']['source_document']
                    if title in used_in_category:
                        continue
                    used_in_category.add(title)
                    chosen.append({'id': 'CUAD-' + key[:16], **case})
                    selected_count += 1
                    if selected_count == per_label:
                        break
                if selected_count != per_label:
                    raise ValueError('Insufficient distinct sources for ' + name + '/' + category + '/' + str(label))
        reference_audit.case_ids(chosen)
        audit_rows = [reference_audit.check_case(case, documents) for case in chosen]
        if any(row['source_alignment'] != 'GREEN' for row in audit_rows):
            raise ValueError('Prepared source alignment failed')
        titles = {case['reference_provenance']['source_document'] for case in chosen}
        cohorts[name] = {'schema_version': VERSION, 'cohort': name, **source,
            'case_count': len(chosen), 'source_document_count': len(titles), 'cases': chosen,
            'cases_sha256': benchmark.digest(chosen), 'candidate_counts': counts,
            'excluded_documents': sorted(excluded), 'source_alignment': 'GREEN', 'reference_integrity': 'AMBER',
            'audit_rows': audit_rows, 'authorizes_execution': False,
            'reference_status': 'Provisional annotation-derived strata; independent semantic review pending.'}
        excluded.update(titles)
    all_cases = [case for cohort in cohorts.values() for case in cohort['cases']]
    reference_audit.case_ids(all_cases)
    packet = reference_audit.review_packet(all_cases, seed=seed + ':blind-order')
    return {'schema_version': VERSION, **source, 'seed': seed, 'per_label': per_label,
        'planned_cases': len(all_cases), 'excluded_test_documents': sorted(test_titles),
        'excluded_history_documents': sorted(prior_titles), 'history_cases_sha256': history_bindings,
        'partial_windows_excluded': partial, 'cohorts': cohorts, 'review_packet': packet,
        'model_calls': 0, 'authorizes_execution': False,
        'scope': 'Previously unused public contracts outside the published test split; model training exposure unknown. '
                 'Annotation strata are provisional. No model, live-scale, business or operational qualification.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--history', type=Path, nargs='+', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    if args.output_dir.exists():
        raise FileExistsError('Prepared output already exists')
    report = prepare(args.archive, [json.loads(path.read_text()) for path in args.history])
    args.output_dir.mkdir(parents=True, exist_ok=False)
    contents = {name + '-candidates.json': cohort for name, cohort in report['cohorts'].items()}
    contents['review-packet.json'] = report['review_packet']
    summary = {key: value for key, value in report.items() if key not in ('cohorts', 'review_packet')}
    summary.update(prepared_at=datetime.now(timezone.utc).isoformat(),
        review_packet_sha256=report['review_packet']['packet_sha256'],
        cohorts={name: {key: value for key, value in cohort.items() if key not in ('cases', 'audit_rows')}
                 for name, cohort in report['cohorts'].items()})
    contents['preparation-report.json'] = summary
    for name, content in contents.items():
        with (args.output_dir / name).open('x') as stream:
            json.dump(content, stream, indent=2)
            stream.write('\n')
    print(json.dumps({'planned_cases': report['planned_cases'], 'cohorts': {
        name: {key: cohort[key] for key in ('case_count', 'source_document_count', 'source_alignment', 'reference_integrity')}
        for name, cohort in report['cohorts'].items()}, 'model_calls': 0, 'authorizes_execution': False}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
