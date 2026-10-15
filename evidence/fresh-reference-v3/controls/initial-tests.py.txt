import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import public_benchmark as benchmark
import fresh_reference_preparation_v3 as prep
from test_public_review_cohorts_v2 import archive, document, h


class FreshPreparationControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.archive = self.root/'synthetic.zip'; self.freeze = self.root/'freeze.json'
        docs = [document(i) for i in range(100)]; self.blob = archive(docs); self.archive.write_bytes(self.blob)
        case = {'id':'old','input':{'category':'Governing Law','excerpt':docs[1]['paragraphs'][0]['context'][:1800]},
                'reference_provenance':{'source_document':docs[1]['title']}}
        self.histories = [{'cases':[case],'cases_sha256':benchmark.digest([case])}]
        (self.root/'history.json').write_text(json.dumps(self.histories[0]))
        self.record = {'schema_version':'fabric.fresh-reference-preparation/v3','seed':prep.SEED,'per_label':10,
                       'planned_cases':80,'history_files':['history.json'],'exposed_hashes':[h('exposed synthetic example')],
                       'excluded_hashes':sorted([h(case['input']['excerpt']),h('exposed synthetic example')]),
                       'archive_sha256':hashlib.sha256(self.blob).hexdigest(),'source_sha256':{'history.json':hashlib.sha256((self.root/'history.json').read_bytes()).hexdigest()},
                       'output_destinations':{'first':'fresh-reference-v3-local/first','second':'fresh-reference-v3-local/second'},
                       'public_destination':'evidence/fresh-reference-v3/prepared','authorizes_execution':False}
        for obj, name, value in [(prep,'ROOT',self.root),(prep,'LOCAL_ROOT',self.root/'local'),(prep,'CLAIM_ROOT',self.root/'claims'),
                                  (prep,'PUBLIC',self.root/'public'),(benchmark,'ARCHIVE_SHA256',self.record['archive_sha256'])]:
            p=patch.object(obj,name,value);p.start();self.addCleanup(p.stop)
        p=patch.object(prep,'snapshot',side_effect=lambda path:copy.deepcopy(self.record));p.start();self.addCleanup(p.stop)
        p=patch.object(prep,'require_ready',return_value='a'*40);self.ready=p.start();self.addCleanup(p.stop)
        self.ci={'headSha':'a'*40,'status':'completed','conclusion':'success'}

    def prepared(self):
        return prep.sampler.prepare(self.archive,self.histories,exposed_excerpt_hashes=self.record['exposed_hashes'],seed=prep.SEED)

    def frozen(self):
        prep.freeze(self.archive,self.freeze)

    def test_pass_flag_cannot_hide_incomplete_failed_or_typed_wrong_development(self):
        good={'stage_passed':True,'completed_model_calls':73,'planned_model_calls':73,'final_correct':73,
              'unrun_model_calls':0,'harmful_checker_changes':0,'prior_correct_regressions':[],
              'prior_history_correct':64,'prior_history_planned':65,'baseline':[{}]*73}
        integrity={'audit_processes':2,'all_three_artifacts_byte_identical':True,'frozen_sources_unchanged':True,'frozen_source_files':97}
        prep.validate_development(good,integrity)
        for key,value in [('stage_passed',1),('completed_model_calls',72),('final_correct',72),
                          ('unrun_model_calls',1),('harmful_checker_changes',1),('prior_correct_regressions',['x']),
                          ('prior_history_correct',63),('baseline',[{}]*72)]:
            bad=copy.deepcopy(good);bad[key]=value
            with self.subTest(key=key), self.assertRaises(ValueError):prep.validate_development(bad,integrity)
        for key,value in [('audit_processes',1),('all_three_artifacts_byte_identical',False),('frozen_sources_unchanged',False)]:
            bad=dict(integrity);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):prep.validate_development(good,bad)

    def test_freeze_is_exclusive_and_covers_complete_snapshot(self):
        self.frozen(); record=json.loads(self.freeze.read_text())
        for key,value in self.record.items():self.assertEqual(value,record[key])
        with self.assertRaises(FileExistsError):self.frozen()

    def test_changed_snapshot_or_freeze_refused_before_sampler_and_claim(self):
        self.frozen(); self.record['seed']='changed'
        with patch.object(prep.sampler,'prepare') as call:
            with self.assertRaises(ValueError):prep.run(self.archive,self.freeze,'first',self.ci)
            call.assert_not_called()
        self.assertFalse(prep.CLAIM_ROOT.exists())

    def test_ci_failure_refused_before_sampler_and_claim(self):
        self.frozen();self.ready.side_effect=ValueError('CI missing')
        with patch.object(prep.sampler,'prepare') as call:
            with self.assertRaises(ValueError):prep.run(self.archive,self.freeze,'first',self.ci)
            call.assert_not_called()
        self.assertFalse(prep.CLAIM_ROOT.exists())

    def test_wrong_slot_and_second_without_first_are_refused(self):
        self.frozen()
        for slot in ('third','../first','second'):
            with self.subTest(slot=slot),patch.object(prep.sampler,'prepare') as call:
                with self.assertRaises(ValueError):prep.run(self.archive,self.freeze,slot,self.ci)
                call.assert_not_called()

    def test_full_eighty_case_reproduction_then_exclusive_publication(self):
        self.frozen()
        prep.run(self.archive,self.freeze,'first',self.ci)
        prep.run(self.archive,self.freeze,'second',self.ci)
        for name in prep.NAMES:
            self.assertEqual((prep.LOCAL_ROOT/'first'/name).read_bytes(),(prep.LOCAL_ROOT/'second'/name).read_bytes())
        result=prep.publish(self.archive,self.freeze)
        self.assertEqual(80,result['planned_cases']);self.assertEqual(0,result['model_calls'])
        self.assertFalse(result['authorizes_execution'])
        for name in prep.NAMES:self.assertTrue((prep.PUBLIC/name).is_file())
        with self.assertRaises(FileExistsError):prep.publish(self.archive,self.freeze)

    def test_consumed_slot_cannot_be_retried_after_sampler_failure(self):
        self.frozen()
        with patch.object(prep.sampler,'prepare',side_effect=ValueError('synthetic failure')) as call:
            with self.assertRaises(ValueError):prep.run(self.archive,self.freeze,'first',self.ci)
            self.assertEqual(1,call.call_count)
        self.assertTrue((prep.CLAIM_ROOT/'first.json').exists())
        self.assertTrue((prep.LOCAL_ROOT/'first/failure.json').exists())
        with patch.object(prep.sampler,'prepare') as call:
            with self.assertRaises(FileExistsError):prep.run(self.archive,self.freeze,'first',self.ci)
            call.assert_not_called()

    def test_unexpected_report_does_not_publish_a_partial_cohort(self):
        self.frozen();report=self.prepared();report['cohorts']['qualification']['cases'].pop()
        with patch.object(prep.sampler,'prepare',return_value=report):
            with self.assertRaises(ValueError):prep.run(self.archive,self.freeze,'first',self.ci)
        self.assertFalse((prep.LOCAL_ROOT/'first/qualification-candidates.json').exists())

    def test_reference_packet_source_overlap_and_authority_corruption_refused(self):
        original=self.prepared()
        for kind in ('packet','source','authority','label'):
            report=copy.deepcopy(original)
            if kind=='packet':report['review_packet']['cases'][0]['reference']={'relevant':True}
            elif kind=='source':
                c=report['cohorts']['qualification']['cases'];c[1]['reference_provenance']['source_document']=c[0]['reference_provenance']['source_document']
            elif kind=='authority':report['authorizes_execution']=True
            else:report['cohorts']['qualification']['reference_integrity']='GREEN'
            with self.subTest(kind=kind),self.assertRaises(ValueError):prep.validate_report(report,self.record)

    def test_changed_reproduction_prevents_publication(self):
        self.frozen();prep.run(self.archive,self.freeze,'first',self.ci);prep.run(self.archive,self.freeze,'second',self.ci)
        path=prep.LOCAL_ROOT/'second/review-packet.json';path.write_text(path.read_text()+' ')
        with self.assertRaises(ValueError):prep.publish(self.archive,self.freeze)
        self.assertFalse(prep.PUBLIC.exists())


if __name__=='__main__':unittest.main()
