"""Pinned owner-adopted references for the frozen v3 experiment; no transport."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
VERIFIER='public-clause-adopted-review-v3'
COHORT_FILES={g:'evidence/fresh-reference-v3/prepared/'+g+'-candidates.json' for g in ('qualification','confirmation')}
PACKET_FILE='evidence/fresh-reference-v3/prepared/review-packet.json'
PREPARATION_FILE='evidence/fresh-reference-v3/prepared/preparation-report.json'
RAW_FILE='evidence/fresh-reference-v3/review-intake/raw-review.json'
REVIEW_FILE='evidence/fresh-reference-v3/review-intake/normalized-review.json'
SUMMARY_FILE='evidence/fresh-reference-v3/review-intake/summary.json'
ADOPTION_PATH=ROOT/'evidence/clause-reference-v3/adoption.json'
ADOPTION_SHA256='a1ab6587be2e371089ae56c472f8b3d6a93d188222014916d0d8c89059555d09'
APPROVAL_SHA256='53f86f9ecb832212354f68dd0fba53cf4fee0b549356a4568c267b0681c248b7'
FILE_PINS={'evidence/fresh-reference-v3/prepared/qualification-candidates.json': '925c2a19fff0b0d5678ed1a4b95a061d22c0182e6503f426f7ae0273ea926208', 'evidence/fresh-reference-v3/prepared/confirmation-candidates.json': 'cf9a06230b147d8a6f954127b266599974bcbaa206f8615e181b551b852ffb5e', 'evidence/fresh-reference-v3/prepared/review-packet.json': 'c61a25be34bb4e6c3a6330ccb4d4ecb8a38612f65bdcab6c2a6f0f316cdfa3b5', 'evidence/fresh-reference-v3/prepared/preparation-report.json': '08f56949a0ece1e1779cac1e176bcfe5121c7c0f2c8bcd1d502e00197d6087ba', 'evidence/fresh-reference-v3/review-intake/raw-review.json': 'fbe8ace34637dc107c8070eaa4babbcba59c8de80349894c906d1383472157de', 'evidence/fresh-reference-v3/review-intake/normalized-review.json': '1f5ccf0634acbc45bfe16f36231a6398baf7df7ee6a333d68e6393066d226ec3', 'evidence/fresh-reference-v3/review-intake/summary.json': '7fcd2c7c59ca860efb6ac64dd19101a72e4b2fae237c5dcd511a6ddbb70d8762', 'evidence/fresh-reference-v3/review-intake/intake-report.json': 'c95510938af0ac5231abfeef5b61d0c793f052a6c9ba36c766443922d634dc2e', 'evidence/fresh-reference-v3/review-plan.json': '69af6ab2ae06b9a9eb8e268c1d23661a81d47fa2592e852225f0bca51aaf9cb1'}
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from jsonschema import Draft202012Validator
import clause_decision as clause
import public_benchmark as benchmark
import reference_review

def require(condition, message):
    if not condition: raise ValueError(message)


def propose():
    inputs = {}
    for name, pin in FILE_PINS.items():
        raw = (ROOT/name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == pin, 'Prepared reference input changed')
        inputs[name] = json.loads(raw)
    groups = {}
    sources = {}
    for group, name in COHORT_FILES.items():
        bundle = inputs[name];cases = bundle['cases']
        require(len(cases) == 40 and benchmark.digest(cases) == bundle['cases_sha256'], 'Cohort denominator or digest changed')
        require(all(c['origin'] == 'actual-exposed' for c in cases), 'Public exposure label changed')
        ids = {c['id'] for c in cases}
        require(len(ids) == 40 and {r['case_id'] for r in bundle['audit_rows']} == ids, 'Source audit coverage changed')
        sources[group] = {r['source_document'] for r in bundle['audit_rows']}
        groups[group] = cases
    require(not sources['qualification'] & sources['confirmation'], 'Source cohorts overlap')
    review = inputs[REVIEW_FILE];summary = inputs[SUMMARY_FILE]
    require(benchmark.digest(review['cases']) == benchmark.digest(inputs[RAW_FILE]['cases']), 'Normalized review decisions or JSON types changed')
    require(review['raw_submission_sha256'] == FILE_PINS[RAW_FILE]
            and summary['raw_submission_sha256'] == FILE_PINS[RAW_FILE], 'Raw review binding changed')
    report = reference_review.assess([c for group in groups.values() for c in group], [inputs[PACKET_FILE]], review)
    require(summary['planned_cases'] == 80 and benchmark.digest(report) == summary['report_sha256'], 'Complete review intake changed')
    rows = {r['case_id']:r for r in report['cases']}
    converted = {}
    for group, cases in groups.items():
        converted[group] = []
        for case in cases:
            row = rows[case['id']];judgment = row['review'];result = deepcopy(case)
            decision = 'needs_review' if judgment['status'] == 'unresolved' else 'relevant' if judgment['relevant'] else 'irrelevant'
            result['reference'] = {'decision':decision}
            result['reference_sha256'] = benchmark.digest(result['reference'])
            result['reference_adoption'] = {
                'policy':'public-clause-decision/v1', 'reference_set_version':'v3',
                'original_reference':deepcopy(case['reference']), 'original_reference_sha256':case['reference_sha256'],
                'review_status':judgment['status'], 'review_row_sha256':benchmark.digest(judgment),
                'raw_review_sha256':FILE_PINS[RAW_FILE], 'disposition':row['disposition']}
            converted[group].append(result)
    return {'schema_version':'fabric.proposed-clause-references/v3', 'status':'proposed', 'approval':None,
            'source_input_sha256':deepcopy(FILE_PINS), 'raw_review_sha256':FILE_PINS[RAW_FILE],
            'normalized_review_sha256':benchmark.digest(review), 'reviewer':deepcopy(review['reviewer']),
            'counts':deepcopy(report['counts']), 'planned_cases':80, 'cohorts':converted,
            'adjudications':[{'case_id':r['case_id'], 'original_reference':r['provisional_reference'],
                             'proposed_reference':{'decision':'relevant' if r['review']['relevant'] else 'irrelevant'},
                             'rationale':r['review']['rationale'], 'review_row_sha256':benchmark.digest(r['review'])}
                            for r in report['cases'] if r['disposition']=='disputed'],
            'reference_integrity':'AMBER', 'authorizes_execution':False,
            'scope':'Complete proposed model-review reference policy only; not adopted, human legal validation, independent quality or authority. All 80 original cases, both explicit proposed corrections and five needs-review mappings retained; historical references and scores unchanged.'}


def adopt(proposal, approval):
    require(benchmark.digest(proposal) == benchmark.digest(propose()), 'Proposal changed from complete reviewed inputs')
    fields = {'schema_version','decision','proposal_sha256','raw_review_sha256','owner_quote','at',
              'preserve_historical_scores','adopt_disputed_corrections','map_unresolved_to_needs_review','authorizes_execution'}
    require(isinstance(approval, dict) and set(approval) == fields, 'Explicit owner adoption record required')
    require(approval['schema_version'] == 'fabric.reference-owner-decision/v3'
            and approval['decision'] == 'adopt'
            and approval['proposal_sha256'] == benchmark.digest(proposal)
            and approval['raw_review_sha256'] == FILE_PINS[RAW_FILE]
            and reference_review.nonempty(approval['owner_quote'])
            and all(approval[k] is True for k in ('preserve_historical_scores','adopt_disputed_corrections','map_unresolved_to_needs_review'))
            and approval['authorizes_execution'] is False, 'Owner decision does not adopt the complete policy')
    try:
        require(datetime.fromisoformat(approval['at'].replace('Z','+00:00')).utcoffset() is not None, 'Adoption timestamp needs timezone')
    except (TypeError, AttributeError, ValueError):
        raise ValueError('Invalid adoption timestamp') from None
    result = deepcopy(proposal)
    result.update(schema_version='fabric.adopted-clause-references/v3', status='adopted',
                  approval=deepcopy(approval), proposal_sha256=benchmark.digest(proposal), reference_integrity='GREEN',
                  scope='Owner-adopted model-review policy only; local trust anchors do not authenticate the human or establish legal truth, workload qualification or authority.')
    return result


def load_references(path=None):
    require(reference_review.sha256(ADOPTION_SHA256) and reference_review.sha256(APPROVAL_SHA256), 'New references are not adopted and pinned')
    try:
        raw = Path(ADOPTION_PATH if path is None else path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == ADOPTION_SHA256, 'Adopted reference file changed')
        record = json.loads(raw)
        require(benchmark.digest(record['approval']) == APPROVAL_SHA256, 'Owner approval binding changed')
        expected = adopt(propose(), record['approval'])
        require(benchmark.digest(record) == benchmark.digest(expected), 'Adopted reference reconstruction changed')
        return record
    except (OSError, KeyError, TypeError, ValueError):
        raise ValueError('Missing, changed or invalid adopted v3 references') from None


def valid_reference(case):
    try:
        for group in load_references()['cohorts'].values():
            for known in group:
                if known['id'] == case.get('id'):
                    return benchmark.digest(known) == benchmark.digest(case)
    except (ValueError, AttributeError, TypeError):
        pass
    return False


def verify(case, answer):
    if not valid_reference(case): return 'AMBER'
    return 'GREEN' if Draft202012Validator(clause.SCHEMA).is_valid(answer) and answer == case['reference'] else 'RED'

