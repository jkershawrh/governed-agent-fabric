import copy
import unittest
from datetime import datetime,timedelta,timezone
import clause_decision as clause
import clause_evidence as evidence
import workload_pipeline as pipeline
from scripts import run_clause_evidence_v3 as runner


class EvidenceRunnerTests(unittest.TestCase):
    def setUp(self):
        self.profile={'id':'test-evidence','api_base':'https://example.test/v1','model':'test','system_fingerprint':'fp','max_tokens':128,'timeout_seconds':30}

    def report(self,bundles):
        rows=[];now=datetime.now(timezone.utc)
        for i,bundle in enumerate(bundles):
            for w in bundle['plan']['workloads']:
                case=w['cases'][0];answer=case['reference'];start=now+timedelta(seconds=i*33)
                row={'case_id':case['id'],'workload_id':w['id'],'candidate_id':w['candidates'][0]['id'],
                    'trial':1,'outcome':'completed','output':answer,'output_sha256':pipeline.digest(answer),
                    'binding_sha256':pipeline.digest(runner.binding(w)),'automatic_retries':0,
                    'local_elapsed_seconds':1,'quality':'GREEN','started_at':start.isoformat(),'finished_at':(start+timedelta(seconds=1)).isoformat()}
                if w['id']=='model-v3':
                    raw={'decision':answer['decision'],'evidence':None,'fact':None}
                    if answer['decision']=='relevant':
                        raw.update(evidence=case['input']['excerpt'],fact='72 days' if case['id']=='AUTHORED-unit-present' else 'three months')
                    checked=evidence.check(case['input'],raw);checked.pop('answer');row.update(checked)
                    row.update(model_calls=1,model_calls_attempted=1,reported_model='test',reported_system_fingerprint='fp',usage={'prompt_tokens':100,'completion_tokens':50,'total_tokens':150})
                rows.append(row)
        return {'trials':rows,'visited_cases':len(bundles),'unrun_decisions':0,'stop_reason':None}

    def test_probe_keeps_real_failure_and_confirmation_separate(self):
        b=runner.bundles_for('probe',self.profile);q=runner.bundles_for('qualification',self.profile)
        self.assertEqual(9,len(b));self.assertEqual(40,len(q));runner.validate_bundles(b);runner.validate_bundles(q)
        self.assertEqual('CUAD-1be1b6967cd0e20c',b[-1]['plan']['workloads'][1]['cases'][0]['id'])
        unused={c['id'] for c in clause.load_references()['cohorts']['confirmation40']}
        self.assertFalse(unused & {x['plan']['workloads'][0]['cases'][0]['id'] for x in b+q})
        for changed in (b[:-1],b[::-1]):
            with self.assertRaises(ValueError):runner.validate_bundles(changed)

    def test_grade_distinguishes_guarded_correction_from_raw_model_correctness(self):
        bundles=runner.bundles_for('probe',self.profile);r=self.report(bundles)
        row=r['trials'][-1];case=bundles[-1]['plan']['workloads'][1]['cases'][0]
        raw={'decision':'relevant','evidence':'written notice of non-renewal to the other Party no less than 120 prior to the applicable expiry date','fact':'120 days'}
        checked=evidence.check(case['input'],raw);checked.pop('answer');row.update(checked)
        summary=runner.summarize(r,bundles,'probe')
        group=summary['candidate_statistics']['model-v3']
        self.assertEqual(9,group['final_correct']);self.assertEqual(8,group['raw_correct'])
        self.assertEqual(1,group['guard_interventions']);self.assertEqual(3,group['accepted_completions'])
        self.assertEqual(6,group['correct_review_requests']);self.assertTrue(summary['stage_passed'])

    def test_tampered_trace_identity_and_output_never_pass_audit(self):
        bundles=runner.bundles_for('probe',self.profile);r=self.report(bundles)
        for key,value in [('evidence_check',{}),('model_evidence_sha256','0'*64),('reported_model','other'),('output_sha256','0'*64),('binding_sha256','0'*64)]:
            changed=copy.deepcopy(r);changed['trials'][1][key]=value
            with self.assertRaises(ValueError):runner.summarize(changed,bundles,'probe')

    def test_all_case_gate_retains_wrong_missing_late_and_stopped_trials(self):
        bundles=runner.bundles_for('probe',self.profile);r=self.report(bundles)
        for mode in ('wrong','missing','late','usage','stopped'):
            changed=copy.deepcopy(r);row=changed['trials'][-1]
            if mode=='missing':changed['trials'].pop();changed['unrun_decisions']=1
            elif mode=='wrong':
                checked=evidence.check(bundles[-1]['plan']['workloads'][1]['cases'][0]['input'],{'decision':'irrelevant','evidence':None,'fact':None})
                answer=checked.pop('answer');row.update(checked,output=answer,output_sha256=pipeline.digest(answer),quality='RED')
            elif mode=='late':row['local_elapsed_seconds']=41
            elif mode=='usage':row['usage']['total_tokens']=None
            else:changed['stop_reason']='mechanical-failure'
            self.assertFalse(runner.summarize(changed,bundles,'probe')['stage_passed'],mode)


if __name__=='__main__':unittest.main()
