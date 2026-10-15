"""Frozen two-process public-reference preparation; never runs inference."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import socket
import clause_combined_development_v13 as development
import public_benchmark as benchmark
import reference_audit
from scripts import prepare_public_review_v2 as sampler

ROOT = Path(__file__).resolve().parent
LOCAL_ROOT = ROOT.parent/'fresh-reference-v3-local'
CLAIM_ROOT = ROOT.parent/'.fresh-reference-preparation-v3-claims'
PUBLIC = ROOT/'evidence/fresh-reference-v3/prepared'
require_ready = development.require_ready
SEED = 'public-review-cohorts-v3'
NAMES = ('qualification-candidates.json', 'confirmation-candidates.json', 'review-packet.json', 'preparation-report.json')
DECLARATION = 'evidence/fresh-reference-v3/declaration.json'
PROTOCOL = 'docs/fresh-reference-protocol-v3.md'
DEV_FREEZE = 'evidence/clause-combined-development-v13/pre-run-freeze.json'
DEV_RESULTS = 'evidence/clause-combined-development-v13/results/'
sha = development.sha
encoded = development.encoded
exclusive = development.exclusive
require = development.require


def now():
    return datetime.now(timezone.utc).isoformat()


def read(name):
    return json.loads((ROOT/name).read_text())


def validate_development(summary, integrity):
    require(summary.get('stage_passed') is True, 'Development prerequisite failed')
    for key,value in {'completed_model_calls':73,'planned_model_calls':73,'final_correct':73,
                      'unrun_model_calls':0,'harmful_checker_changes':0,
                      'prior_history_correct':64,'prior_history_planned':65}.items():
        require(type(summary.get(key)) is int and summary[key]==value, 'Incomplete development prerequisite')
    require(summary.get('prior_correct_regressions')==[] and len(summary.get('baseline',[]))==73,
            'Development preservation or baseline coverage failed')
    require(type(integrity.get('audit_processes')) is int and integrity['audit_processes']==2
            and integrity.get('all_three_artifacts_byte_identical') is True
            and integrity.get('frozen_sources_unchanged') is True
            and type(integrity.get('frozen_source_files')) is int and integrity['frozen_source_files']==97,
            'Complete matching development audits required')


def snapshot(archive):
    declaration=read(DECLARATION)
    require(declaration['seed']==SEED and declaration['planned_cohorts']=={'qualification':40,'confirmation':40}
            and declaration['required_distinct_source_documents']==80, 'Declared sampling scope changed')
    require(sha(ROOT/PROTOCOL)==declaration['protocol_sha256']
            and sha(ROOT/DEV_FREEZE)==declaration['candidate_freeze_sha256'], 'Declared protocol or candidate changed')
    pins={**declaration['candidate_source_sha256'],**declaration['sampler_source_sha256'],
          **declaration['history_file_sha256']}
    require(all(sha(ROOT/name)==pin for name,pin in pins.items()), 'Declared source bytes changed')
    require(sha(archive)==declaration['archive_sha256']==benchmark.ARCHIVE_SHA256, 'Archive bytes changed')
    summary,rows,marker=development.audit(ROOT.parent/'clause-combined-v13-local',ROOT/DEV_FREEZE)
    integrity=read(DEV_RESULTS+'integrity-check.json');validate_development(summary,integrity)
    reconstructed={'summary.json':encoded(summary),'trials.jsonl':''.join(json.dumps(row)+'\n' for row in rows).encode(),
                   'experiment-started.json':encoded(marker)}
    require(set(integrity['artifact_sha256'])==set(reconstructed), 'Development audit coverage changed')
    for name,raw in reconstructed.items():
        require(raw==(ROOT/DEV_RESULTS/name).read_bytes()
                and hashlib.sha256(raw).hexdigest()==integrity['artifact_sha256'][name], 'Development result bytes changed')
    frozen=read(DEV_FREEZE)
    require(frozen['profile_sha256']==declaration['candidate_profile_sha256'], 'Selected runtime profile changed')
    history_files=sorted(declaration['history_file_sha256']);histories=[read(name) for name in history_files]
    history_bindings=[];historical_hashes=set()
    for bundle in histories:
        require(bundle['cases_sha256']==benchmark.digest(bundle['cases']), 'History case binding changed')
        history_bindings.append(bundle['cases_sha256'])
        historical_hashes.update(hashlib.sha256(case['input']['excerpt'].encode()).hexdigest() for case in bundle['cases'])
    exposed=set()
    for case in development.cases():
        exposed.add(hashlib.sha256(case['input']['excerpt'].encode()).hexdigest())
        for message in development.worker.build_messages(case['input']):
            if message['role']=='user':
                payload=json.loads(message['content'])
                if 'excerpt' in payload:exposed.add(hashlib.sha256(payload['excerpt'].encode()).hexdigest())
    extra=[DECLARATION,PROTOCOL,DEV_FREEZE,DEV_RESULTS+'integrity-check.json',DEV_RESULTS+'ci-before-dispatch.json',
           *[DEV_RESULTS+name for name in reconstructed], 'fresh_reference_preparation_v3.py',
           'tests/test_fresh_reference_preparation_v3.py','evidence/fresh-reference-v3/control-protocol.md','requirements.txt']
    pins.update({name:sha(ROOT/name) for name in extra})
    return {'schema_version':'fabric.fresh-reference-preparation/v3','seed':SEED,'per_label':10,'planned_cases':80,
            'source_sha256':pins,'archive_sha256':sha(archive),'history_files':history_files,
            'history_cases_sha256':history_bindings,'exposed_hashes':sorted(exposed),
            'excluded_hashes':sorted(exposed|historical_hashes),'python_version':platform.python_version(),
            'output_destinations':{'first':'fresh-reference-v3-local/first','second':'fresh-reference-v3-local/second'},
            'public_destination':'evidence/fresh-reference-v3/prepared','authorizes_execution':False}


def freeze(archive, path):
    if Path(path).exists() or CLAIM_ROOT.exists() or LOCAL_ROOT.exists() or PUBLIC.exists():
        raise FileExistsError('Preparation already frozen or consumed')
    record = {**snapshot(archive),'at':now()}
    Path(path).parent.mkdir(parents=True,exist_ok=True);exclusive(Path(path),encoded(record))
    return record


def load(archive, path):
    record=json.loads(Path(path).read_text());development.timestamp(record.get('at'))
    require(benchmark.digest(record)==benchmark.digest({**snapshot(archive),'at':record['at']}),
            'Preparation freeze or input bindings changed')
    require(all(sha(ROOT/name)==pin for name,pin in record['source_sha256'].items()), 'Bound source bytes changed')
    require(sha(archive)==record['archive_sha256'], 'Bound archive bytes changed')
    return record


def validate_report(report, record):
    try:
        require(report['seed']==record['seed']==SEED and type(report['per_label']) is int
                and report['per_label']==10 and type(report['planned_cases']) is int and report['planned_cases']==80,
                'Preparation denominators or seed changed')
        require(type(report['model_calls']) is int and report['model_calls']==0
                and report['authorizes_execution'] is False, 'Unexpected inference or authority')
        require(report['archive_sha256']==record['archive_sha256'] and set(report['cohorts'])=={'qualification','confirmation'},
                'Archive or cohort coverage changed')
        histories=histories_for(record)
        require(report['history_cases_sha256']==[b['cases_sha256'] for b in histories], 'History bindings changed')
        history_sources={c['reference_provenance']['source_document'] for b in histories for c in b['cases']}
        require(set(report['excluded_history_documents'])==history_sources, 'History source exclusion changed')
        excluded_sources=history_sources|set(report['excluded_test_documents'])
        expected={(category,label):10 for category in benchmark.DEFINITIONS for label in (True,False)}
        all_cases=[]
        for name,cohort in report['cohorts'].items():
            cases=cohort['cases'];reference_audit.case_ids(cases)
            require(len(cases)==40 and type(cohort['case_count']) is int and cohort['case_count']==40
                    and type(cohort['source_document_count']) is int and cohort['source_document_count']==40,
                    'Incomplete cohort')
            require(cohort['source_alignment']=='GREEN' and cohort['reference_integrity']=='AMBER'
                    and cohort['authorizes_execution'] is False and cohort['cases_sha256']==benchmark.digest(cases),
                    'Cohort source/reference binding changed')
            require(len(cohort['audit_rows'])==40 and {r['case_id'] for r in cohort['audit_rows']}=={c['id'] for c in cases}
                    and all(r['source_alignment']=='GREEN' and r['reference_integrity']=='AMBER' for r in cohort['audit_rows']),
                    'Incomplete source audit')
            counts=Counter()
            for case in cases:
                require(case['origin']=='actual-exposed' and set(case['reference'])=={'relevant'}
                        and type(case['reference']['relevant']) is bool and benchmark.valid_reference(case),
                        'Provisional reference contract changed')
                counts[(case['input']['category'],case['reference']['relevant'])]+=1
            require(counts==expected,'Provisional strata changed');all_cases.extend(cases)
        reference_audit.case_ids(all_cases)
        sources={c['reference_provenance']['source_document'] for c in all_cases}
        excerpts={hashlib.sha256(c['input']['excerpt'].encode()).hexdigest() for c in all_cases}
        require(len(sources)==len(excerpts)==80 and not sources&excluded_sources
                and not excerpts&set(record['excluded_hashes']), 'Source or excerpt independence failed')
        packet=reference_audit.review_packet(all_cases,seed=benchmark.digest([sampler.VERSION,SEED,'blind-order']))
        require(benchmark.digest(packet)==benchmark.digest(report['review_packet']), 'Blinded packet changed')
        require(report['exposed_excerpt_sha256']==benchmark.digest(record['exposed_hashes'])
                and report['excluded_excerpt_count']==len(record['excluded_hashes']), 'Excerpt exclusion binding changed')
    except (KeyError,TypeError,AttributeError):
        raise ValueError('Malformed preparation report') from None
    return report


def histories_for(record):
    return [json.loads((ROOT/name).read_text()) for name in record['history_files']]


def run(archive, path, slot, ci):
    require(slot in ('first','second'),'Unknown preparation slot')
    record=load(archive,path);head=require_ready(path,ci);output=LOCAL_ROOT/slot
    if output.exists() or (CLAIM_ROOT/(slot+'.json')).exists():raise FileExistsError('Preparation slot consumed')
    if slot=='second':verify_slot(path,'first')
    claim={'slot':slot,'at':now(),'freeze_sha256':sha(path),'head_sha':head,'attempt_consumed':True}
    CLAIM_ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
    exclusive(CLAIM_ROOT/(slot+'.json'),encoded(claim));output.mkdir(parents=True,exist_ok=False,mode=0o700)
    exclusive(output/'claim.json',encoded(claim))
    try:
        report=validate_report(sampler.prepare(archive,histories_for(record),
            exposed_excerpt_hashes=record['exposed_hashes'],per_label=10,seed=SEED),record)
        contents={name+'-candidates.json':cohort for name,cohort in report['cohorts'].items()}
        contents['review-packet.json']=report['review_packet']
        summary={k:v for k,v in report.items() if k not in ('cohorts','review_packet')}
        summary['cohorts']={n:{k:v for k,v in c.items() if k not in ('cases','audit_rows')} for n,c in report['cohorts'].items()}
        summary['review_packet_sha256']=report['review_packet']['packet_sha256']
        contents['preparation-report.json']=summary
        require(set(contents)==set(NAMES),'Prepared artifact coverage changed')
        load(archive,path)
        for name,value in contents.items():exclusive(output/name,encoded(value))
        receipt={'slot':slot,'freeze_sha256':sha(path),'head_sha':head,'succeeded':True,
                 'artifact_sha256':{name:sha(output/name) for name in NAMES},'planned_cases':80,'model_calls':0}
        exclusive(output/'receipt.json',encoded(receipt));return receipt
    except BaseException as error:
        exclusive(output/'failure.json',encoded({'slot':slot,'error_type':type(error).__name__,
                                                'attempt_consumed':True,'retry_permitted':False}))
        raise


def verify_slot(path,slot):
    output=LOCAL_ROOT/slot
    require((output/'receipt.json').is_file(),'A complete first preparation is required')
    receipt=json.loads((output/'receipt.json').read_text());claim=json.loads((output/'claim.json').read_text())
    require(claim==json.loads((CLAIM_ROOT/(slot+'.json')).read_text()) and claim['slot']==slot
            and claim['freeze_sha256']==sha(path) and claim['attempt_consumed'] is True, 'Preparation claim changed')
    require(receipt['succeeded'] is True and receipt['slot']==slot and receipt['freeze_sha256']==sha(path)
            and receipt['head_sha']==claim['head_sha'] and set(receipt['artifact_sha256'])==set(NAMES)
            and all(sha(output/name)==pin for name,pin in receipt['artifact_sha256'].items()), 'Preparation receipt or artifact changed')
    return receipt


def publish(archive, path):
    if PUBLIC.exists() or (PUBLIC.parent/'integrity-check.json').exists():raise FileExistsError('Preparation already published')
    record=load(archive,path);first=verify_slot(path,'first');second=verify_slot(path,'second')
    require(first['head_sha']==second['head_sha'],'Reproduction commits differ')
    require(all((LOCAL_ROOT/'first'/name).read_bytes()==(LOCAL_ROOT/'second'/name).read_bytes() for name in NAMES),
            'Prepared artifacts differ between processes')
    PUBLIC.mkdir(parents=True,exist_ok=False)
    for name in NAMES:exclusive(PUBLIC/name,(LOCAL_ROOT/'first'/name).read_bytes())
    result={'schema_version':'fabric.public-review-preparation-integrity/v3','at':now(),'freeze_sha256':sha(path),
            'preparation_processes':2,'all_four_artifacts_byte_identical':True,'planned_cases':80,
            'source_document_count':80,'prior_source_overlap':0,'prior_exact_excerpt_overlap':0,
            'cross_cohort_source_overlap':0,'cross_cohort_exact_excerpt_overlap':0,
            'artifact_sha256':{name:sha(PUBLIC/name) for name in NAMES},'source_files':len(record['source_sha256']),
            'sources_unchanged':True,'model_calls':0,'reference_integrity':'AMBER','authorizes_execution':False,
            'scope':'Source and preparation integrity only; no semantic reference, model-quality or production claim'}
    exclusive(PUBLIC.parent/'integrity-check.json',encoded(result));return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','run','publish'));parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--freeze',type=Path,required=True);parser.add_argument('--slot',choices=('first','second'))
    parser.add_argument('--ci',type=Path);args=parser.parse_args()
    def no_network(*args,**kwargs):raise RuntimeError('Preparation cannot use the network')
    socket.socket.connect=no_network;socket.create_connection=no_network
    if args.mode=='freeze':result=freeze(args.archive,args.freeze)
    elif args.mode=='run':
        require(args.slot is not None and args.ci is not None,'Slot and CI evidence required')
        result=run(args.archive,args.freeze,args.slot,json.loads(args.ci.read_text()))
    else:result=publish(args.archive,args.freeze)
    print(json.dumps({k:result[k] for k in ('planned_cases','model_calls','reference_integrity','authorizes_execution','succeeded') if k in result}))
    return 0


if __name__=='__main__':raise SystemExit(main())
