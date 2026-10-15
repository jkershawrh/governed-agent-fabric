"""Pinned proposed/adopted references; no candidate tuning or inference."""
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
from jsonschema import Draft202012Validator

import clause_decision as clause
import public_benchmark as benchmark
import reference_review

ROOT = Path(__file__).resolve().parent
VERIFIER = 'public-clause-adopted-review-v2'
COHORT_FILES = {g: 'evidence/fresh-reference-v2/prepared/'+g+'-candidates.json'
                for g in ('qualification', 'confirmation')}
PACKET_FILE = 'evidence/fresh-reference-v2/prepared/review-packet.json'
PREPARATION_FILE = 'evidence/fresh-reference-v2/prepared/preparation-report.json'
RAW_FILE = 'evidence/fresh-reference-v2/review-intake/raw-review.json'
REVIEW_FILE = 'evidence/fresh-reference-v2/review-intake/normalized-review.json'
SUMMARY_FILE = 'evidence/fresh-reference-v2/review-intake/summary.json'
FILE_PINS = {
    COHORT_FILES['qualification']: '15acc1901221d8a3ed3f25ea16dffa959eaef312ba855dcf8e60d5b282c053cf',
    COHORT_FILES['confirmation']: 'cf805124b18ac9a99fa549c2fddeea7262e9008cf1846a5e368310429ec9f4b7',
    PACKET_FILE: '73e84476659defd2009ca0223b578805c0b5951fcfb12bac42c1dd89751e260e',
    PREPARATION_FILE: 'c3587ed9a19f911d8cfbe69a6f97083e07a571d2536ff38042eddfb87eef167c',
    RAW_FILE: '90cfb3bbb4f4564660e0158afc3ba4ba479ded128b109562c03a0d95a5f4ab51',
    REVIEW_FILE: 'e93f4a2a2c73761246147fc92c4869f65feb2371384fa32930a7d49d0dda6b5d',
    SUMMARY_FILE: '29f5f1f9ef43828da3cb51da628cec972be5c6eb66a69e6ca1814aad0ca49f6d'}
ADOPTION_PATH = ROOT/'evidence/clause-reference-v2/adoption.json'
# Set only after explicit owner adoption. A proposal or self-approved file is
# deliberately insufficient; these anchors are trusted local configuration.
ADOPTION_SHA256 = '5b43d169c3b2152df8b6130871277350173f693e67835a6a774f4a80a71839ba'
APPROVAL_SHA256 = 'e325177dc220002e7861a0c8ef55cf048dfc9078ef3cbc00afa5c4e35e9862a4'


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
                'policy':'public-clause-decision/v1', 'reference_set_version':'v2',
                'original_reference':deepcopy(case['reference']), 'original_reference_sha256':case['reference_sha256'],
                'review_status':judgment['status'], 'review_row_sha256':benchmark.digest(judgment),
                'raw_review_sha256':FILE_PINS[RAW_FILE], 'disposition':row['disposition']}
            converted[group].append(result)
    return {'schema_version':'fabric.proposed-clause-references/v2', 'status':'proposed', 'approval':None,
            'source_input_sha256':deepcopy(FILE_PINS), 'raw_review_sha256':FILE_PINS[RAW_FILE],
            'normalized_review_sha256':benchmark.digest(review), 'reviewer':deepcopy(review['reviewer']),
            'counts':deepcopy(report['counts']), 'planned_cases':80, 'cohorts':converted,
            'adjudications':[{'case_id':r['case_id'], 'original_reference':r['provisional_reference'],
                             'proposed_reference':{'decision':'relevant' if r['review']['relevant'] else 'irrelevant'},
                             'rationale':r['review']['rationale'], 'review_row_sha256':benchmark.digest(r['review'])}
                            for r in report['cases'] if r['disposition']=='disputed'],
            'reference_integrity':'AMBER', 'authorizes_execution':False,
            'scope':'Proposed model-review reference policy only; not adopted, human legal validation, independent quality or authority.'}


def adopt(proposal, approval):
    require(benchmark.digest(proposal) == benchmark.digest(propose()), 'Proposal changed from complete reviewed inputs')
    fields = {'schema_version','decision','proposal_sha256','raw_review_sha256','owner_quote','at',
              'preserve_historical_scores','adopt_disputed_corrections','map_unresolved_to_needs_review','authorizes_execution'}
    require(isinstance(approval, dict) and set(approval) == fields, 'Explicit owner adoption record required')
    require(approval['schema_version'] == 'fabric.reference-owner-decision/v2'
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
    result.update(schema_version='fabric.adopted-clause-references/v2', status='adopted',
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
        raise ValueError('Missing, changed or invalid adopted v2 references') from None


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


def plan_for(case, profile):
    require(valid_reference(case), 'New references must be adopted before plan preparation')
    from clause_live_v6 import PROCEDURE, ADAPTER
    from proxy_inference import validate_profile
    validate_profile(profile)
    require(profile['max_tokens']==128 and profile['timeout_seconds']==30, 'V6 evaluation budget changed')
    plan = clause.plan_for(case, {'id':'lexical-v1'}, live=False)
    plan['id'] = 'clause-reference-v2-' + case['id']
    plan['workloads'][0].update(id='baseline-v6',verifier=VERIFIER)
    model = clause.plan_for(case, profile, live=True)['workloads'][0]
    model.update(id='model-v6',verifier=VERIFIER,procedure_revision=PROCEDURE,adapter=ADAPTER)
    model['candidates'][0]['id'] = profile['id'] + '-v6'
    plan['workloads'].append(model)
    return plan
