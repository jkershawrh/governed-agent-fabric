import copy,importlib,os,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch

t=importlib.import_module(os.environ.get('CASCADE_PRODUCER_MODULE','cascade_selective_v2'))

class DevelopmentAdmissionTests(unittest.TestCase):
    def test_relative_plan_reaches_frozen_commit_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/'plan';plan.mkdir()
            (plan/'packet.json').write_text(json.dumps({'payload':{}}));(plan/'references.json').write_text('{}')
            previous=Path.cwd()
            try:
                os.chdir(root)
                with patch.object(t,'ROOT',root),patch.object(t.subprocess,'check_output',side_effect=RuntimeError('commit verification reached')) as check:
                    with self.assertRaisesRegex(RuntimeError,'commit verification reached'):
                        t.score(Path('plan'),root/'observations',root/'score.json')
                    self.assertEqual(check.call_args[0][0][2],'HEAD:plan/packet.json')
            finally:os.chdir(previous)
    def fixture(self):
        p={'development_required_cohorts':['v1','v2','v3','v4','v5','v6','cascade-v1'],
           'development_min_correct':29,'development_min_cv_fraction':.9,
           'baselines':['rules','svc','logistic','nearest']}
        gate={'complete_cases_by_cohort':{c:dict.fromkeys(p['baselines'],32) for c in p['development_required_cohorts']},
              'unsupported_availability_by_cohort':{c:dict.fromkeys(p['baselines'],0) for c in p['development_required_cohorts']},
              'fast_path_errors_by_cohort':dict.fromkeys(p['development_required_cohorts'],0),
              'hybrid_cv_fractions':{'svc':.95,'logistic':.95}}
        return {'development_gate':gate,'inference_calls':0},p
    def test_complete_development_is_required(self):
        b,p=self.fixture();t.require_development(b,p)
        del b['development_gate']['complete_cases_by_cohort']['v6']
        with self.assertRaises(ValueError):t.require_development(b,p)
    def test_quality_and_safety_cannot_be_averaged_away(self):
        for field,value in [('complete_cases_by_cohort',28),('unsupported_availability_by_cohort',1)]:
            b,p=self.fixture();b['development_gate'][field]['cascade-v1']['rules']=value
            with self.assertRaises(ValueError):t.require_development(b,p)
    def test_wrong_fast_path_blocks_fresh_test(self):
        b,p=self.fixture();b['development_gate']['fast_path_errors_by_cohort']['cascade-v1']=1
        with self.assertRaises(ValueError):t.require_development(b,p)
    def test_low_cv_and_live_development_are_refused(self):
        b,p=self.fixture();b['development_gate']['hybrid_cv_fractions']['svc']=.89
        with self.assertRaises(ValueError):t.require_development(b,p)
        b,p=self.fixture();b['inference_calls']=1
        with self.assertRaises(ValueError):t.require_development(b,p)
