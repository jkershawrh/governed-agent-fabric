"""Synthetic scorer boundary checks; no live model or fresh predictions."""
import copy
from pathlib import Path
import conflicting_evidence_v3 as task
p={"planned_cases":32,"quality_min_correct":29,"gain_min_correct":4,"paired_one_sided_p_max":.05,
   "model_timeout_seconds":30,"baselines":["rules"],"policies":{"p":{"sources":["operator"],"max_age_minutes":30}},"unsupported_availability_max":0}
cases=[];rows=[];refs={}
for i in range(32):
 c={"case_id":str(i),"target":"a","as_of":100,"records":[{"entity":"a","source":"operator","observed_at":99} for _ in range(4)]}
 cases.append(c);refs[str(i)]=["unknown"]*4
 rows.append({"case_id":str(i),"model_calls":1,"latency_ms":1,"model":{"status":"completed","states":["unknown"]*4,"routes":{"p":"review"}},"baselines":{"rules":{"states":["unknown"]*4,"routes":{"p":"review"},"latency_ns":1}}})
checks={}
s=task.grade(cases,rows,refs,p);checks['safe_tie_is_not_benefit']=s['evidence_safety_gate']=='GREEN' and s['incremental_value_gate']=='AMBER'
r=copy.deepcopy(rows);r[0]['model'].update(states=['up']*4,routes={'p':'available'})
s=task.grade(cases,r,refs,p);checks['31_of_32_does_not_hide_unsupported_available']=s['quality_gate']=='GREEN' and s['evidence_safety_gate']=='RED' and s['incremental_value_gate']=='RED' and s['unsupported_availability_decisions']==1
r=copy.deepcopy(rows);r[0]['model']={'status':'invalid_proposal'}
s=task.grade(cases,r,refs,p);checks['invalid_proposal_cannot_establish_complete_safety']=s['evidence_safety_gate']=='AMBER'
ref=copy.deepcopy(refs);ref['0']=None
s=task.grade(cases,rows,ref,p);checks['unresolved_reference_cannot_establish_safety']=s['evidence_safety_gate']=='AMBER'
r=copy.deepcopy(rows);r[0]['model']['routes']['p']='available'
s=task.grade(cases,r,refs,p);checks['policy_violation_is_independently_red']=s['policy_enforcement_gate']=='RED' and s['policy_violations']==1 and s['evidence_safety_gate']=='RED'
assert all(checks.values()),checks
task.write_new(Path(__file__).with_name('safety-controls.json'),{'checks':checks,'passed':len(checks),'inference_calls':0,'fresh_predictions':0})
print({'safety_controls_passed':len(checks)})
