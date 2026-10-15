"""Compute aggregate source/hash capacity without exposing or selecting cases."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

STUDY=Path(__file__).resolve().parent
WORK=STUDY.parent
ROOT=WORK/'governed-agent-fabric'
sys.path.insert(0,str(ROOT))
from scripts import prepare_public_review_v1 as original
import clause_combined_development_v13 as active
from capacity import pools_for,capacity

sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
text_sha=lambda text:hashlib.sha256(text.encode()).hexdigest()
digest=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def main(output):
    freeze=json.loads((STUDY/'study-freeze.json').read_text())
    for name,pin in freeze['repository_source_sha256'].items():
        assert sha(ROOT/name)==pin, 'Repository source binding changed'
    for name,pin in freeze['study_source_sha256'].items():
        assert sha(STUDY/name)==pin, 'Study source binding changed'
    for name,pin in freeze['history_file_sha256'].items():
        assert sha(ROOT/name)==pin, 'History bytes changed'
    assert sha(WORK/'qualification-data/cuad-67faa0e-data.zip')==freeze['archive_sha256']
    histories=[json.loads((ROOT/name).read_text()) for name in freeze['history_file_sha256']]
    documents,test_titles,source=original._source(WORK/'qualification-data/cuad-67faa0e-data.zip')
    history_titles,history_bindings=original._history_sources(histories,documents)
    excluded_titles=test_titles|history_titles
    candidates,partial=original._candidates(documents,excluded_titles,source)
    historical_hashes={text_sha(case['input']['excerpt']) for bundle in histories for case in bundle['cases']}
    exposed_cases=active.cases()
    assert len(exposed_cases)==73 and active.candidate.pipeline.digest(exposed_cases)==freeze['active_cases_sha256']
    exposed_hashes={text_sha(case['input']['excerpt']) for case in exposed_cases}
    prompt_hashes=set()
    for case in exposed_cases:
        for message in active.worker.build_messages(case['input']):
            if message['role']=='user':
                payload=json.loads(message['content'])
                if 'excerpt' in payload:prompt_hashes.add(text_sha(payload['excerpt']))
    excluded_hashes=historical_hashes|exposed_hashes|prompt_hashes
    rows=[];groups=[];original_counts={}
    for category in sorted(candidates):
        for label in (True,False):
            group=category+' | '+('provisional-positive' if label else 'provisional-negative')
            groups.append(group)
            values=candidates[category][label]
            original_counts[group]={'windows':len(values),'source_documents':len({case['reference_provenance']['source_document'] for _,case in values})}
            for _,case in values:
                source_id=case['reference_provenance']['source_document']
                assert source_id not in excluded_titles
                rows.append((group,source_id,text_sha(case['input']['excerpt'])))
    unique_rows=sorted(set(rows))
    allowed=[row for row in unique_rows if row[2] not in excluded_hashes]
    owners=defaultdict(set)
    for _,source_id,excerpt_hash in allowed:owners[excerpt_hash].add(source_id)
    pools=pools_for(unique_rows,excluded_hashes,groups)
    matching=capacity(pools,20)
    all_subsets=all(row['passed'] for row in matching['subset_checks'])
    passed=matching['assigned']==matching['required']==80 and all_subsets
    assert len(matching['subset_checks'])==15
    assert all(not (sources&excluded_titles) for sources in pools.values())
    # No case/window, source name or temporary assignment is included below.
    result={'schema_version':'future-source-capacity/v1','study_freeze_sha256':sha(STUDY/'study-freeze.json'),
            'scope':'Conservative metadata source/hash capacity only; no cohort preparation or semantic qualification',
            'archive_sha256':source['archive_sha256'],'original_test_sources':len(test_titles),
            'history_sources':len(history_titles),'excluded_sources':len(excluded_titles),
            'remaining_source_documents':len(set(documents)-excluded_titles),'history_case_bindings':history_bindings,
            'raw_stratum_counts':original_counts,'partial_windows_excluded':partial,'raw_metadata_rows':len(rows),
            'distinct_metadata_rows':len(unique_rows),'metadata_rows_sha256':digest(unique_rows),
            'historical_excerpt_hashes':len(historical_hashes),'exposed_case_excerpt_hashes':len(exposed_hashes),
            'exposed_prompt_excerpt_hashes':len(prompt_hashes),'all_excluded_excerpt_hashes':len(excluded_hashes),
            'metadata_rows_removed_for_prior_excerpt':len(unique_rows)-len(allowed),
            'cross_source_duplicate_excerpt_hashes':sum(len(values)>1 for values in owners.values()),
            'metadata_rows_removed_by_single_owner':sum(source_id!=min(owners[h]) for _,source_id,h in allowed),
            'single_owner_stratum_source_counts':{group:len(pools[group]) for group in sorted(pools)},
            'source_pools_sha256':digest({group:sorted(pools[group]) for group in sorted(pools)}),
            'capacity':matching,'minimum_subset_slack':min(row['slack'] for row in matching['subset_checks']),
            'feasibility_color':'GREEN' if passed else 'RED','feasibility_passed':passed,
            'temporary_metadata_allocation_used':True,'allocation_retained':False,'case_windows_selected':0,
            'review_packets_created':0,'case_preparation_performed':False,'new_model_calls':0,
            'reference_integrity':'AMBER','production_eligible':False,'authorizes_execution':False,
            'limitations':['A sufficient ownership construction; failure would not prove the unrestricted pool infeasible.',
                           'Provisional annotation strata are not accepted semantic references.',
                           'No sampling seed, selected windows, cohorts or independent judgments are produced.',
                           'Public pretraining exposure and uses outside retained workspace history remain unknown.']}
    for name,pin in freeze['repository_source_sha256'].items():assert sha(ROOT/name)==pin
    for name,pin in freeze['study_source_sha256'].items():assert sha(STUDY/name)==pin
    with Path(output).open('x') as stream:json.dump(result,stream,indent=2,sort_keys=True);stream.write('\n')
    print(json.dumps({'feasibility':result['feasibility_color'],'assigned_metadata_slots':matching['assigned'],
                      'required_metadata_slots':80,'minimum_subset_slack':result['minimum_subset_slack'],
                      'case_windows_selected':0,'new_model_calls':0}))


if __name__=='__main__':main(sys.argv[1])
