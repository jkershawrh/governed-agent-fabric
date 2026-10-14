import tempfile
import unittest
from pathlib import Path
from bounded_qualification import commit,load_checkpoint,percentile,request_body,compare_answer,cpu_cores

class BoundedQualificationTests(unittest.TestCase):
    def test_checkpoint_exclusive_and_binding_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'stage.json';commit(p,{'binding':'a','status':'completed','model_calls':1})
            self.assertEqual(1,load_checkpoint(p,'a')['model_calls'])
            with self.assertRaises(FileExistsError):commit(p,{})
            with self.assertRaises(ValueError):load_checkpoint(p,'b')
    def test_pending_intent_never_becomes_automatic_retry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'stage.json';commit(p,{'binding':'a','status':'intent-recorded'})
            with self.assertRaises(ValueError):load_checkpoint(p,'a')
    def test_answer_comparison_preserves_boolean_type_and_citations(self):
        self.assertFalse(compare_answer({'authorizes_execution':0},{'authorizes_execution':False}))
        self.assertFalse(compare_answer({'evidence_ids':['E2']},{'evidence_ids':['E1']}))
    def test_small_sample_percentile_is_nearest_rank(self):
        self.assertEqual(9,percentile([1,3,9],.95))
        self.assertIsNone(percentile([],.95))
    def test_request_scope_schema_and_budget(self):
        r=request_body({'cases':[],'authorizes_execution':False},'granite-8b-w8a8-cpu');self.assertEqual(384,r['max_tokens']);self.assertEqual(0,r['temperature']);self.assertNotIn('tools',r)
        self.assertIn('response_format',r)
    def test_resource_cpu_nano_and_milli_units(self):
        self.assertEqual(.25,cpu_cores('250000000n'));self.assertEqual(.25,cpu_cores('250m'))
        self.assertIsNone(cpu_cores('unknown'));self.assertIsNone(cpu_cores(True))
    def test_stage_pending_intent_blocks_transport_dispatch(self):
        from qualification_runner import stage
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);commit(p/'X.intent.json',{'status':'intent-recorded'})
            with patch('qualification_runner.request') as transport:
                with self.assertRaises(ValueError):stage({'example':'protocol'},p,'X',None)
                transport.assert_not_called()
    def test_real_cancel_command_creates_no_dispatch_checkpoint(self):
        import json,subprocess,sys
        from qualification_runner import source_hashes,ROOT
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);protocol=p/'protocol.json';protocol.write_text(json.dumps({'source_sha256_by_file':source_hashes()}))
            r=subprocess.run([sys.executable,str(ROOT/'qualification_runner.py'),'cancel','--protocol',str(protocol),'--directory',str(p/'journal')],capture_output=True,text=True,timeout=30,check=True)
            result=json.loads(r.stdout.split('QUALIFICATION_REPORT=',1)[1]);self.assertEqual(0,result['model_calls']);self.assertEqual(0,result['key_acquisitions']);self.assertFalse((p/'journal'/'cancel-before-dispatch.intent.json').exists())
