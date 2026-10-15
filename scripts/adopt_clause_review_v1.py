"""Reproduce the owner-approved three-way reference adoption; no inference."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import public_benchmark as b
import reference_review
from scripts.intake_blinded_review_v1 import COHORTS, PACKETS, RAW_SHA256

ROOT=Path(__file__).resolve().parents[1]

def build():
    intake=ROOT/'evidence/blinded-reference-review-v1/intake'
    summary=json.loads((intake/'summary.json').read_text())
    for name,sha in summary['input_file_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:
            raise ValueError('Reviewed source input changed')
    raw=(intake/'raw-review.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RAW_SHA256:raise ValueError('Raw review changed')
    review=json.loads((intake/'normalized-review.json').read_text())
    if review['cases']!=json.loads(raw)['cases']:raise ValueError('Normalized review changed')
    groups={k:json.loads((ROOT/v).read_text())['cases'] for k,v in COHORTS.items()}
    report=reference_review.assess([c for group in groups.values() for c in group],
        [json.loads((ROOT/p).read_text()) for p in PACKETS],review)
    if b.digest(report)!=summary['report_sha256']:raise ValueError('Review intake changed')
    rows={r['case_id']:r for r in report['cases']}
    approval={'owner_quote':"yes let's do both",'date_local':'2026-10-14','timezone':'America/Chicago',
        'decision':'Adopt relevant/irrelevant/needs_review with separate business-completion accounting; retain all cases and original scores.',
        'scope':'Bounded public clause experiment; separate original-selector TDD exception is recorded in the consumer repository.'}
    cohorts={}
    for group,cases in groups.items():
        adopted=[]
        for case in cases:
            row=rows[case['id']];judgment=row['review'];copy=deepcopy(case)
            decision='needs_review' if judgment['status']=='unresolved' else 'relevant' if judgment['relevant'] else 'irrelevant'
            copy['reference']={'decision':decision};copy['reference_sha256']=b.digest(copy['reference'])
            copy['reference_adoption']={'policy':'public-clause-decision/v1','original_reference':deepcopy(case['reference']),
                'original_reference_sha256':case['reference_sha256'],'review_status':judgment['status'],
                'review_row_sha256':b.digest(judgment),'raw_review_sha256':RAW_SHA256,'disposition':row['disposition']}
            adopted.append(copy)
        cohorts[group]=adopted
    return {'schema_version':'fabric.adopted-clause-references/v1','approval':approval,
        'source_input_sha256':summary['input_file_sha256'],'raw_review_sha256':RAW_SHA256,
        'normalized_review_sha256':b.digest(review),'reviewer':review['reviewer'],
        'adjudications':[{'case_id':r['case_id'],'original_reference':r['provisional_reference'],
                         'adopted_reference':{'decision':'relevant' if r['review']['relevant'] else 'irrelevant'},
                         'rationale':r['review']['rationale'],'review_row_sha256':b.digest(r['review'])}
                         for r in report['cases'] if r['disposition']=='disputed'],
        'cohorts':cohorts,'authorizes_execution':False,
        'scope':'Owner-adopted model-review references; no human legal validation or training-exposure guarantee.'}

if __name__=='__main__':
    output=Path(sys.argv[1])
    with output.open('x') as f:f.write(json.dumps(build(),indent=2)+'\n')
    print(hashlib.sha256(output.read_bytes()).hexdigest())
