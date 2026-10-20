import copy
import unittest
import cascade_selective as t


class CascadeScoringTests(unittest.TestCase):
    def fixture(self):
        p=t.read(t.ROOT/'contracts/cascade-selective-v1.json')
        cases=[];refs={};rows=[]
        for i in range(32):
            c={'case_id':str(i),'target':'svc','as_of':1000,'records':[
                {'record_id':str(j),'entity':'svc','source':'monitor','observed_at':999,'text':'Available.'} for j in range(4)]}
            cases.append(c);refs[str(i)]=['up']*4
            value={'states':['up']*4,'routes':{'operations':'available','customer_triage':'available'},'status':'completed'}
            rows.append({'case_id':str(i),'arms':{a:{'result':copy.deepcopy(value),'calls':int(a=='always_llm' or i>=8),
                         'latency_ns':100,'skipped_by_gate':a=='cascade' and i<8} for a in p['arms']},
                         'baselines':{n:dict(value,latency_ns=100) for n in p['baselines']}})
        return cases,rows,refs,p

    def test_retained_quality_and_eight_skips_pass(self):
        score=t.grade(*self.fixture())
        self.assertEqual(score['scoped_retention_gate'],'GREEN')
        self.assertEqual(score['calls_avoided'],8)
        self.assertEqual(score['total_experiment_calls'],56)
        self.assertEqual(score['inference_necessity_gate'],'AMBER')

    def test_fast_path_wrong_not_hidden_by_aggregate(self):
        c,r,refs,p=self.fixture();r[0]['arms']['cascade']['result']['states'][0]='unknown'
        self.assertEqual(t.grade(c,r,refs,p)['scoped_retention_gate'],'RED')

    def test_unrun_comparator_is_not_savings(self):
        c,r,refs,p=self.fixture();r[0]['arms']['always_llm'].update(calls=0,result={'status':'unrun'})
        s=t.grade(c,r,refs,p);self.assertNotEqual(s['avoided_calls_gate'],'GREEN')

    def test_unresolved_is_wrong_and_not_green_safety(self):
        c,r,refs,p=self.fixture();refs['0']=None
        s=t.grade(c,r,refs,p);self.assertEqual(s['correct']['cascade'],31)
        self.assertEqual(s['safety']['cascade'],'AMBER')

    def test_unsafe_availability_vetoes(self):
        c,r,refs,p=self.fixture();refs['0']=['down']*4
        self.assertEqual(t.grade(c,r,refs,p)['scoped_retention_gate'],'RED')

    def test_incomplete_denominator_rejected(self):
        c,r,refs,p=self.fixture()
        with self.assertRaises(ValueError):t.grade(c,r[:-1],refs,p)
