"""Pinned CUAD excerpts, annotation-derived reference agreement and fixed baseline."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

ARCHIVE_SHA256 = 'f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a'
SCHEMA = {'type': 'object', 'properties': {'relevant': {'type': 'boolean'}},
          'required': ['relevant'], 'additionalProperties': False}
DEFINITIONS = {
    'Governing Law': "A clause specifying which state's or country's law governs interpretation of the agreement.",
    'Notice Period To Terminate Renewal': 'A clause stating the notice period required to prevent or terminate renewal of the agreement.'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def valid_reference(case):
    ref, provenance = case.get('reference'), case.get('reference_provenance', {})
    return (case.get('origin') == 'actual-exposed' and isinstance(ref, dict)
            and set(ref) == {'relevant'} and type(ref['relevant']) is bool
            and case.get('reference_sha256') == digest(ref)
            and provenance.get('dataset') == 'CUAD-v1'
            and provenance.get('archive_sha256') == ARCHIVE_SHA256
            and bool(provenance.get('source_document'))
            and type(provenance.get('source_start')) is int
            and type(provenance.get('source_end')) is int
            and 0 <= provenance['source_start'] < provenance['source_end'])


def verify(case, answer):
    if not valid_reference(case):
        return 'AMBER'
    return ('GREEN' if isinstance(answer, dict) and set(answer) == {'relevant'}
            and type(answer['relevant']) is bool and answer == case['reference'] else 'RED')


def baseline(data):
    text = data['excerpt'].lower()
    if data['category'] == 'Governing Law':
        relevant = any(phrase in text for phrase in ('governed by', 'governing law', 'laws of'))
    elif data['category'] == 'Notice Period To Terminate Renewal':
        relevant = 'renew' in text and 'notice' in text and any(p in text for p in ('days', 'months', 'prior'))
    else:
        raise ValueError('Unknown category')
    return {'relevant': relevant}


def prepare(archive, *, excluded_documents=(), seed='local-cuad-v1', per_label=6):
    if (not isinstance(excluded_documents, (list, tuple, set, frozenset))
            or any(not isinstance(name, str) or not name for name in excluded_documents)
            or not isinstance(seed, str) or not 1 <= len(seed) <= 128
            or type(per_label) is not int or not 1 <= per_label <= 100):
        raise ValueError('Invalid public benchmark selection parameters')
    excluded_documents = set(excluded_documents)
    data = Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA256:
        raise ValueError('Public benchmark archive digest mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        raw = z.read('test.json')
    documents = json.loads(raw)['data']
    candidates = {category: {True: [], False: []} for category in DEFINITIONS}
    exclusions = {'format_discovery_document': documents[0]['title'], 'partial_windows': 0, 'invalid_reference_groups': 0}
    for document in documents[1:]:
        if document['title'] in excluded_documents:
            continue
        for paragraph_index, paragraph in enumerate(document['paragraphs']):
            text = paragraph['context']
            for category in DEFINITIONS:
                questions = [q for q in paragraph['qas'] if q['id'].endswith('__' + category)]
                if len(questions) != 1:
                    exclusions['invalid_reference_groups'] += 1
                    continue
                answers = questions[0]['answers']
                if any(type(a.get('answer_start')) is not int or not isinstance(a.get('text'), str)
                       or not a['text'] or text[a['answer_start']:a['answer_start']+len(a['text'])] != a['text']
                       for a in answers):
                    exclusions['invalid_reference_groups'] += 1
                    continue
                for start in range(0, len(text), 1800):
                    end = min(start + 1800, len(text))
                    overlap = [a for a in answers if a['answer_start'] < end and a['answer_start']+len(a['text']) > start]
                    full = [a for a in overlap if start <= a['answer_start'] and a['answer_start']+len(a['text']) <= end]
                    if overlap and len(full) != len(overlap):
                        exclusions['partial_windows'] += 1
                        continue
                    identity = document['title'] + ':' + str(paragraph_index) + ':' + category + ':' + str(start)
                    key = hashlib.sha256((seed + identity).encode()).hexdigest()
                    reference = {'relevant': bool(full)}
                    case = {'id': 'CUAD-' + key[:16], 'origin': 'actual-exposed',
                            'input': {'category': category, 'excerpt': text[start:end]},
                            'reference': reference, 'reference_sha256': digest(reference),
                            'reference_provenance': {'dataset': 'CUAD-v1', 'archive_sha256': ARCHIVE_SHA256,
                                'source_document': document['title'], 'source_start': start, 'source_end': end,
                                'question_id': questions[0]['id'], 'original_answers': full}}
                    candidates[category][bool(full)].append((key, case))
    selected = []
    for category in DEFINITIONS:
        used = set()
        for label in (True, False):
            count = 0
            for _, case in sorted(candidates[category][label]):
                name = case['reference_provenance']['source_document']
                if name in used: continue
                used.add(name); selected.append(case); count += 1
                if count == per_label: break
            if count != per_label:
                raise ValueError('Insufficient distinct contracts in a declared stratum')
    return {'schema_version': 'fabric.public-cuad-excerpts/v1', 'archive_sha256': ARCHIVE_SHA256,
            'source_test_json_sha256': hashlib.sha256(raw).hexdigest(), 'case_count': len(selected),
            'cases': selected, 'cases_sha256': digest(selected), 'exclusions': exclusions,
            'selection': {'seed': seed, 'per_label': per_label, 'excluded_documents': sorted(excluded_documents)},
            'candidate_counts': {c: {str(k):len(v) for k,v in strata.items()} for c,strata in candidates.items()},
            'scope': 'Public benchmark excerpts; training contamination unknown; not operational holdout.',
            'authorizes_execution': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    bundle = prepare(args.archive)
    with args.output.open('x') as stream: json.dump(bundle, stream, indent=2); stream.write('\n')
    print(json.dumps({key:bundle[key] for key in ('case_count','cases_sha256','exclusions','candidate_counts')}))
