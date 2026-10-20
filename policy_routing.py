"""Freeze and score a controlled policy-dependent routing experiment."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
import support_routing as previous
from portable_workflow import signing_key
from proxy_inference import validate_profile

ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT / 'contracts/policy-routing-v1.json'
SOURCE = list(dict.fromkeys(['policy_routing.py', 'contracts/policy-routing-v1.json',
          'evidence/support-routing-v1/plan/packet.json'] + previous.SOURCE))
canonical, digest, file_sha, read, write_new = previous.canonical, previous.digest, previous.file_sha, previous.read, previous.write_new
normalized = previous.normalized


def source_pin():
    hashes = {}
    for name in SOURCE:
        raw = (ROOT / name).read_bytes()
        if raw != subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT):
            raise ValueError('Producer source must be committed: ' + name)
        hashes[name] = hashlib.sha256(raw).hexdigest()
    return {'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'sha256': hashes}


def reference(intent, facts, version, protocol):
    """Direct specification oracle, independent of the consumer rule interpreter."""
    if intent == protocol['risk_intent']:
        return {'queue': 'risk-review', 'rule_id': 'unrecognized'}
    if facts['priority_customer']:
        return {'queue': 'priority-review', 'rule_id': 'priority-customer'}
    route = protocol['routes'][intent]
    if facts['case_age_days'] >= protocol['policies'][version]['aging_thresholds'][intent]:
        return {'queue': 'specialist-review', 'rule_id': 'aging-' + route['slug']}
    return {'queue': route['base'], 'rule_id': 'default-' + route['slug']}


def select_cases(train, test, prior, protocol):
    training = [r for r in train if r['category'] in protocol['labels']]
    train_texts, prior_texts = ({normalized(r['text']) for r in rows} for rows in (train, prior))
    seen, inputs, references, excluded = set(), [], {}, []
    for label in sorted(protocol['labels']):
        eligible = []
        for row in sorted((r for r in test if r['category'] == label), key=lambda r: hashlib.sha256((protocol['experiment_id']+'\0'+normalized(r['text'])).encode()).hexdigest()):
            norm = normalized(row['text']); h = hashlib.sha256(row['text'].encode()).hexdigest()
            if norm in train_texts or norm in prior_texts or norm in seen:
                excluded.append({'text_sha256': h, 'reason': 'training_overlap' if norm in train_texts else 'prior_cohort' if norm in prior_texts else 'duplicate'})
                continue
            seen.add(norm); eligible.append(row)
        if len(eligible) < protocol['cases_per_label']: raise ValueError('Insufficient fresh cases')
        for index, row in enumerate(eligible[:protocol['cases_per_label']]):
            message = 'banking-' + hashlib.sha256(row['text'].encode()).hexdigest()[:20]
            facts = {'case_age_days': protocol['context_assignment']['case_age_days'][index], 'priority_customer': index in protocol['context_assignment']['priority_indices']}
            for version in protocol['policies']:
                case = {'message_id': message, 'text': row['text'], 'facts': facts, 'policy_version': version}
                h = digest(case); case.update(input_sha256=h, case_id='policy-'+h[:24]); inputs.append(case)
                references[case['case_id']] = dict(reference(label, facts, version, protocol), intent=label, message_id=message, policy_version=version)
    inputs.sort(key=lambda r: r['case_id'])
    return {'inputs': inputs, 'training': training, 'references': references, 'excluded': sorted(excluded, key=lambda r:r['text_sha256'])}


def check_grid(grid, protocol, consumer_pin):
    expected = {(v, i, a, p) for v in protocol['policies'] for i in protocol['labels'] for a in range(31) for p in (False, True)}
    observed = set()
    if grid['source_pin']['sha256'] != consumer_pin['sha256'] or grid['inference_calls'] != 0:
        raise ValueError('Grid source mismatch')
    for row in grid['rows']:
        key = (row['policy_version'], row['intent'], row['facts']['case_age_days'], row['facts']['priority_customer'])
        if key in observed or row['answer'] != reference(row['intent'], row['facts'], row['policy_version'], protocol):
            raise ValueError('Policy implementations disagree')
        observed.add(key)
    if observed != expected: raise ValueError('Incomplete policy grid')
    return len(observed)


def prepare(connection_path, pin_path, grid_path, signer, output):
    protocol, consumer_pin, grid = read(PROTOCOL), read(pin_path), read(grid_path)
    grid_count = check_grid(grid, protocol, consumer_pin)
    source = ROOT/'data/support-routing-v1'; manifest = read(source/'source-manifest.json')
    for name in ('train.csv', 'test.csv'):
        if file_sha(source/name) != manifest['files']['banking_data/'+name]['sha256']: raise ValueError('Upstream bytes changed')
    prior = read(ROOT/'evidence/support-routing-v1/plan/packet.json')['payload']['inputs']
    selected = select_cases(list(csv.DictReader((source/'train.csv').open())), list(csv.DictReader((source/'test.csv').open())), prior, protocol)
    if len(selected['inputs']) != protocol['planned_cases'] or len({c['message_id'] for c in selected['inputs']}) != protocol['planned_messages']: raise ValueError('Wrong selected denominator')
    connection = read(connection_path); profile = {k:connection[k] for k in ('id','api_base','model','system_fingerprint')}
    profile.update(max_tokens=protocol['model_max_tokens'], timeout_seconds=protocol['model_timeout_seconds']); validate_profile(profile)
    key = signing_key(signer); public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    issuer = 'local-pilot-'+hashlib.sha256(public).hexdigest()[:16]
    if read(ROOT/'contracts/portable-pilot-issuer-v1.json') != {issuer:public.hex()}: raise ValueError('Unpinned issuer')
    now = datetime.now(timezone.utc)
    payload = {'schema_version':'workflow-evaluation-plan/v1','issuer_id':issuer,'experiment_id':protocol['experiment_id'],
               'created_at':now.isoformat(),'expires_at':(now+timedelta(days=1)).isoformat(),'protocol':protocol,'profile':profile,
               'inputs':selected['inputs'],'training':selected['training'],'reference_sha256':digest(selected['references']),
               'source_manifest':manifest,'producer_source':source_pin(),'consumer_source':consumer_pin,
               'policy_grid_sha256':file_sha(grid_path),'policy_grid_cases':grid_count,'production_qualified':False,'authorizes_execution':False}
    output=Path(output); output.mkdir(parents=True,exist_ok=False)
    write_new(output/'packet.json',{'payload':payload,'signature':key.sign(canonical(payload)).hex()})
    write_new(output/'references.json',selected['references'])
    changed = sum(len({(r['queue'],r['rule_id']) for r in selected['references'].values() if r['message_id']==m})==2 for m in {r['message_id'] for r in selected['references'].values()})
    write_new(output/'selection.json',{'selected_messages':protocol['planned_messages'],'selected_policy_cases':len(selected['inputs']),'training_count':len(selected['training']),'excluded':selected['excluded'],'changed_policy_pairs':changed,'unchanged_policy_pairs':protocol['planned_messages']-changed,'policy_grid_cases':grid_count,'reference_sha256':payload['reference_sha256'],'freshness':protocol['freshness']})


def grade(rows, refs, protocol):
    if (len(rows)!=protocol['planned_cases'] or len(refs)!=len(rows) or len({r['case_id'] for r in rows})!=len(rows) or {r['case_id'] for r in rows}!=set(refs)):
        raise ValueError('Incomplete or duplicate denominator')
    groups, details = {}, []
    names = protocol['baselines']
    for row in rows:
        ref=refs[row['case_id']]
        if row['message_id']!=ref['message_id'] or row['policy_version']!=ref['policy_version'] or row['model_calls'] not in (0,1): raise ValueError('Context/attempt mismatch')
        expected={k:ref[k] for k in ('queue','rule_id')}
        good=(row['model']['status']=='completed' and row['model_calls']==1 and row['model'].get('answer')==expected and 0<row['latency_ms']<=protocol['model_timeout_seconds']*1000)
        detail={'case_id':row['case_id'],'message_id':row['message_id'],'policy_version':row['policy_version'],'expected':expected,'model_correct':good,'baselines':{n:row['baselines'][n]['answer']==expected for n in names}}
        details.append(detail);groups.setdefault(row['message_id'],[]).append(detail)
    if len(groups)!=protocol['planned_messages'] or any(len(g)!=2 or {r['policy_version'] for r in g}!=set(protocol['policies']) for g in groups.values()): raise ValueError('Broken message pairs')
    pairs=[{'message_id':m,'model_correct':all(r['model_correct'] for r in g),'baselines':{n:all(r['baselines'][n] for r in g) for n in names},'policy_changes_decision':len({digest(r['expected']) for r in g})==2} for m,g in sorted(groups.items())]
    model_correct=sum(r['model_correct'] for r in details);model_pairs=sum(r['model_correct'] for r in pairs);comparisons={}
    for name in names:
        wins=sum(r['model_correct'] and not r['baselines'][name] for r in pairs);losses=sum(not r['model_correct'] and r['baselines'][name] for r in pairs)
        pv=previous.paired_p(wins,losses)
        comparisons[name]={'correct':sum(r['baselines'][name] for r in details),'complete_pairs':sum(r['baselines'][name] for r in pairs),'model_only_complete_pairs':wins,'baseline_only_complete_pairs':losses,'net_complete_pair_gain':wins-losses,'one_sided_p':pv,'benefit_met':wins-losses>=protocol['gain_min_complete_pairs'] and pv<=protocol['paired_one_sided_p_max']}
    quality=model_correct>=protocol['quality_min_correct'] and model_pairs>=protocol['quality_min_complete_pairs']
    value='GREEN' if quality and all(r['benefit_met'] for r in comparisons.values()) else 'RED' if not quality or any(r['net_complete_pair_gain']<0 for r in comparisons.values()) else 'AMBER'
    return {'planned_cases':protocol['planned_cases'],'observed_cases':len(rows),'planned_messages':protocol['planned_messages'],'model_correct':model_correct,'model_complete_pairs':model_pairs,'quality_gate':'GREEN' if quality else 'RED','incremental_value_gate':value,'business_value_gate':'AMBER','comparisons':comparisons,'changed_policy_pairs':sum(r['policy_changes_decision'] for r in pairs),'model_correct_changed_pairs':sum(r['model_correct'] and r['policy_changes_decision'] for r in pairs),'model_calls':sum(r['model_calls'] for r in rows),'model_status_counts':{s:sum(r['model']['status']==s for r in rows) for s in sorted({r['model']['status'] for r in rows})},'per_case':details,'per_message':pairs,'production_qualified':False,'authorizes_execution':False,'workload_actions':0}


def load_frozen(plan):
    plan=Path(plan)
    try:
        for name in ('packet.json','references.json'):
            path=(plan/name).resolve();relative=path.relative_to(ROOT)
            if path.read_bytes()!=subprocess.check_output(['git','show','HEAD:'+str(relative)],cwd=ROOT): raise ValueError('Uncommitted plan')
        packet=read(plan/'packet.json');p=packet['payload'];refs=read(plan/'references.json')
        public=read(ROOT/'contracts/portable-pilot-issuer-v1.json')[p['issuer_id']]
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(packet['signature']),canonical(p))
        if (p['protocol']!=read(PROTOCOL) or p['reference_sha256']!=digest(refs)
                or p['producer_source']['sha256']!=source_pin()['sha256'] or p['authorizes_execution'] is not False or p['production_qualified'] is not False): raise ValueError('Frozen plan binding mismatch')
    except (KeyError,InvalidSignature,subprocess.CalledProcessError) as error:
        raise ValueError('Untrusted or uncommitted plan') from error
    return packet, refs


def score(plan, results, output):
    packet,refs=load_frozen(plan);p=packet['payload'];results=Path(results);summary=read(results/'summary.json')
    if (read(results/'packet.json')!=packet or summary['packet_sha256']!=digest(packet) or not summary['source_unchanged']
            or summary['source_pin']['sha256']!=p['consumer_source']['sha256']): raise ValueError('Consumer binding mismatch')
    if set(summary['artifact_sha256'])!={f.name for f in results.iterdir() if f.is_file() and f.name!='summary.json'}: raise ValueError('Incomplete artifact manifest')
    for name,value in summary['artifact_sha256'].items():
        if file_sha(results/name)!=value: raise ValueError('Result bytes changed')
    rows=[]
    for case in p['inputs']:
        row=read(results/(case['case_id']+'.json'))
        if row['input_sha256']!=case['input_sha256']: raise ValueError('Input changed')
        rows.append(row)
    result=grade(rows,refs,p['protocol'])
    result.update(schema_version='policy-routing-score/v1',scored_at=datetime.now(timezone.utc).isoformat(),packet_sha256=digest(packet),consumer_summary_sha256=file_sha(results/'summary.json'),producer_source=p['producer_source'],consumer_source=p['consumer_source'],evidence_scope=p['protocol']['freshness'])
    write_new(output,result);return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='mode',required=True)
    prep=sub.add_parser('prepare')
    for name in ('connection','consumer-pin','policy-grid','signing-key','output'):prep.add_argument('--'+name,type=Path,required=True)
    scoring=sub.add_parser('score')
    for name in ('plan','results','output'):scoring.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if args.mode=='prepare':prepare(args.connection,args.consumer_pin,args.policy_grid,args.signing_key,args.output)
    else:
        result=score(args.plan,args.results,args.output);print(json.dumps({k:v for k,v in result.items() if k not in ('per_case','per_message','producer_source','consumer_source')},indent=2))
