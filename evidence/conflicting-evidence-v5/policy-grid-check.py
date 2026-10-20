from pathlib import Path
from itertools import product
import sys,json,hashlib,ast
F=Path('/Users/jkershaw/Documents/Codex/2026-10-14/jus/work/governed-agent-fabric');C=Path('/Users/jkershaw/Documents/Codex/sdavl-inference-pool')
sys.path[:0]=[str(F),str(C)]
import conflicting_evidence_v5 as producer
from sdavl import conflicting_evidence_v5 as consumer
p=producer.read(F/'contracts/conflicting-evidence-v5.json')
patterns=[[(e,s,t) for e,s,t in row] for row in [
 [('a','operator',99)]*4,[('a','operator',69)]*4,[('a','customer',99)]*4,[('a','customer',-20)]*4,[('a','customer',-21)]*4,
 [('a','operator',70),('a','monitor',71),('a','customer',99),('a','operator',69)],
 [('b','operator',99)]*4,[('a','operator',96),('a','monitor',99),('a','operator',99),('a','customer',99)],
 [('a','operator',96),('a','monitor',97),('b','operator',99),('b','customer',100)],
 [('a','operator',101),('a','monitor',69),('a','customer',-21),('b','operator',100)],
 [('a','operator',96),('a','monitor',97),('a','operator',98),('a','operator',99)]]]
rows=[]
for i,pattern in enumerate(patterns):
 case={'target':'a','as_of':1000,'records':[dict(entity=e,source=s,observed_at=t+900) for e,s,t in pattern]}
 for states in product(['up','down','unknown'],repeat=4):
  for name,policy in p['policies'].items():
   a=producer.oracle(case,list(states),policy);b=consumer.apply_policy(case,list(states),policy)
   assert a==b
   rows.append([i,list(states),name,a])
def body(path,name):return ast.dump(next(x for x in ast.parse(path.read_text()).body if isinstance(x,ast.FunctionDef) and x.name==name),include_attributes=False)
assert body(F/'conflicting_evidence_v3.py','oracle')==body(F/'conflicting_evidence_v5.py','oracle')
assert body(C/'sdavl/conflicting_evidence_v3.py','apply_policy')==body(C/'sdavl/conflicting_evidence_v5.py','apply_policy')
for root in [F,C]:
 producer.write_new(root/'evidence/conflicting-evidence-v5/policy-grid-check.json',{'policy_decisions':len(rows),'all_agree':True,'grid_sha256':producer.digest(rows),'patterns_relative_to_100':patterns,'as_of':1000,'observation_offset':900,'states':['up','down','unknown'],'scope':'V5 boundary-grid replay, independently computed producer and consumer; direct reducer fixtures include a future observation to verify exclusion, not input admission.','policy_function_ast_unchanged_from_v3':True,'inference_calls':0})
print(len(rows),'policy decisions agree; policy functions unchanged')
