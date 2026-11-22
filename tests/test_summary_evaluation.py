import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.evaluate_phase4_summaries import evaluate,VietnameseTokenizer

class EvaluationTests(unittest.TestCase):
    def fixture(self,path,reviewed=False):
        data=path/'data';run=path/'run';data.mkdir();run.mkdir()
        (data/'dialogues.jsonl').write_text('{}\n',encoding='utf-8')
        (data/'manifest.json').write_text(json.dumps({'purpose':'pilot_development'}),encoding='utf-8')
        ref={'sample_id':'qa','reference_summary':'Nam kiểm tra dữ liệu.','review_status':'human_reviewed' if reviewed else 'draft_pending_human_review','reviewed_by':'QA_FIXTURE_NOT_REAL_REVIEW' if reviewed else None}
        (data/'annotations.jsonl').write_text(json.dumps(ref)+'\n',encoding='utf-8')
        (run/'run.json').write_text(json.dumps({'input_sha256':hashlib.sha256((data/'dialogues.jsonl').read_bytes()).hexdigest()}),encoding='utf-8')
        (run/'results.jsonl').write_text(json.dumps({'sample_id':'qa','status':'success','generated_summary':ref['reference_summary']})+'\n',encoding='utf-8')
        return data,run
    def test_unicode_tokens_and_no_draft_score(self):
        self.assertIn('kiểm',VietnameseTokenizer().tokenize('Nam kiểm tra.'))
        with tempfile.TemporaryDirectory() as name:
            data,run=self.fixture(Path(name))
            with self.assertRaises(ValueError):evaluate(run,data,'generated_summary')
    def test_reviewed_fixture_and_field_selection(self):
        with tempfile.TemporaryDirectory() as name:
            data,run=self.fixture(Path(name),True);result=evaluate(run,data,'generated_summary')
            self.assertAlmostEqual(result['mean_f1']['rougeL'],1)
            self.assertFalse(result['final_test_claim'])
            with self.assertRaises(ValueError):evaluate(run,data,'display_summary')
    def test_stale_input_refused(self):
        with tempfile.TemporaryDirectory() as name:
            data,run=self.fixture(Path(name),True);(data/'dialogues.jsonl').write_text('changed')
            with self.assertRaises(ValueError):evaluate(run,data,'generated_summary')

    def test_declared_final_split_filters_predictions_and_rejects_group_leakage(self):
        with tempfile.TemporaryDirectory() as name:
            data,run=self.fixture(Path(name),True)
            dialogues=[{'sample_id':'s'+str(i),'group_id':'g'+str(i)} for i in range(3)]
            (data/'dialogues.jsonl').write_text('\n'.join(json.dumps(d) for d in dialogues)+'\n',encoding='utf-8')
            manifest={'purpose':'supervised_group_split','final_test_eligible':True,'samples':[dict(**d,role=role) for d,role in zip(dialogues,['train','validation','test'])]}
            (data/'manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
            refs=[{'sample_id':d['sample_id'],'reference_summary':'Nam kiểm tra dữ liệu.','review_status':'human_reviewed','reviewed_by':'QA_FIXTURE_ONLY'} for d in dialogues]
            (data/'annotations.jsonl').write_text('\n'.join(json.dumps(r) for r in refs)+'\n',encoding='utf-8')
            (run/'results.jsonl').write_text('\n'.join(json.dumps({'sample_id':d['sample_id'],'status':'success','generated_summary':'Nam kiểm tra dữ liệu.'}) for d in dialogues)+'\n',encoding='utf-8')
            meta={'method':'vit5','input_sha256':hashlib.sha256((data/'dialogues.jsonl').read_bytes()).hexdigest()}
            (run/'run.json').write_text(json.dumps(meta),encoding='utf-8')
            result=evaluate(run,data,'generated_summary',scope='test')
            self.assertEqual(result['samples'],1);self.assertTrue(result['final_test_claim'])
            meta['classifier_training']={'draft_trained':False,'train_group_ids':['g2'],'dev_group_ids':[]}
            (run/'run.json').write_text(json.dumps(meta),encoding='utf-8')
            with self.assertRaises(ValueError):evaluate(run,data,'generated_summary',scope='test')
