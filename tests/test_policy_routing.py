import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import policy_routing as routing

class PolicyRoutingTests(unittest.TestCase):
    def setUp(self):self.protocol=routing.read(routing.PROTOCOL)

    def test_reference_priority_and_aging_threshold_are_separate_from_interpreter(self):
        f={'case_age_days':3,'priority_customer':False}
        self.assertEqual({'queue':'payment-status','rule_id':'default-pending'},routing.reference('pending_card_payment',f,'standard-v1',self.protocol))
        self.assertEqual({'queue':'specialist-review','rule_id':'aging-pending'},routing.reference('pending_card_payment',f,'accelerated-v2',self.protocol))
        f['priority_customer']=True
        self.assertEqual('unrecognized',routing.reference('card_payment_not_recognised',f,'accelerated-v2',self.protocol)['rule_id'])
        self.assertEqual('priority-customer',routing.reference('request_refund',f,'accelerated-v2',self.protocol)['rule_id'])

    def test_selection_excludes_training_and_prior_cohort_and_keeps_labels_separate(self):
        p=copy.deepcopy(self.protocol);p.update(cases_per_label=1,planned_messages=6,planned_cases=12)
        train=[];test=[];prior=[]
        for label in p['labels']:
            train.append({'text':'TRAIN '+label,'category':label});prior.append({'text':'PRIOR '+label})
            test.extend([{'text':'train '+label,'category':label},{'text':'prior '+label,'category':label},{'text':'NEW '+label,'category':label}])
        a=routing.select_cases(train,test,prior,p);b=routing.select_cases(train,list(reversed(test)),prior,p)
        self.assertEqual(a,b);self.assertEqual(12,len(a['inputs']));self.assertEqual(12,len(a['excluded']))
        for case in a['inputs']:self.assertEqual({'case_id','message_id','text','facts','policy_version','input_sha256'},set(case))
        self.assertEqual(set(p['labels']),{x['intent'] for x in a['references'].values()})

    def test_paired_unit_is_message_not_call_and_late_outcome_fails_pair(self):
        p=copy.deepcopy(self.protocol);p.update(planned_messages=2,planned_cases=4,quality_min_correct=3,quality_min_complete_pairs=2)
        refs={};rows=[]
        answer={'queue':'risk-review','rule_id':'unrecognized'}
        for i in range(2):
            for version in p['policies']:
                id=str(i)+'-'+version;refs[id]=dict(answer,intent='card_payment_not_recognised',message_id=str(i),policy_version=version)
                rows.append({'case_id':id,'message_id':str(i),'policy_version':version,'model':{'status':'completed','answer':answer},'model_calls':1,'latency_ms':1,'baselines':{n:{'answer':answer} for n in p['baselines']}})
        result=routing.grade(rows,refs,p);self.assertEqual(2,result['model_complete_pairs']);self.assertEqual('AMBER',result['incremental_value_gate'])
        rows[0]['latency_ms']=30001;result=routing.grade(rows,refs,p)
        self.assertEqual(3,result['model_correct']);self.assertEqual(1,result['model_complete_pairs']);self.assertEqual('RED',result['quality_gate'])
        self.assertEqual(1,result['comparisons'][p['baselines'][0]]['baseline_only_complete_pairs'])

    def test_missing_duplicate_or_misgrouped_outcome_never_shrinks_denominator(self):
        with self.assertRaises(ValueError):routing.grade([],{},self.protocol)
        with self.assertRaises(ValueError):routing.grade([{'case_id':'x'}]*120,{'x':{}},self.protocol)

    def test_uncommitted_or_fabricated_plan_is_refused(self):
        with TemporaryDirectory() as directory:
            p=Path(directory);(p/'packet.json').write_text('{"payload":{},"signature":"forged"}');(p/'references.json').write_text('{}')
            with self.assertRaises(ValueError):routing.load_frozen(p)
