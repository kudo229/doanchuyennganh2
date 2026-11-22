from pathlib import Path
import sys
import unittest
import json
import tempfile
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.nlp_summary.split_protocol import validate_supervised_manifest

class SplitProtocolTests(unittest.TestCase):
    def fixture(self):
        dialogues=[{'sample_id':f's{i}','group_id':f'g{i}'} for i in range(3)]
        manifest={'purpose':'supervised_group_split','final_test_eligible':True,
            'samples':[dict(**d,role=role) for d,role in zip(dialogues,['train','validation','test'])]}
        return manifest,dialogues
    def test_valid_explicit_group_roles(self):
        m,d=self.fixture();self.assertEqual(len(validate_supervised_manifest(m,d)),3)
    def test_group_leakage_rejected(self):
        m,d=self.fixture();d[2]['group_id']='g0';m['samples'][2]['group_id']='g0'
        with self.assertRaises(ValueError):validate_supervised_manifest(m,d)
    def test_pilot_and_missing_role_rejected(self):
        m,d=self.fixture();m['purpose']='pilot_development'
        with self.assertRaises(ValueError):validate_supervised_manifest(m,d)
        m,d=self.fixture();m['samples'][2]['role']='train'
        with self.assertRaises(ValueError):validate_supervised_manifest(m,d)

    def test_formal_training_excludes_unreviewed_test_labels(self):
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name);data=directory/'data';data.mkdir()
            dialogues=[];annotations=[];entries=[]
            labels=['GIAO_VIEC','KHAC','QUYET_DINH','THAO_LUAN']
            for i,role in enumerate(['train','validation','test']):
                sid='QA_'+str(i);segments=[{'id':f'{sid}_{j}','sequence_order':j,'speaker':'QA','text':f'Ví dụ QA nhãn {label}.','start':None,'end':None} for j,label in enumerate(labels)]
                dialogues.append({'schema_version':'1.0','sample_id':sid,'group_id':'g'+str(i),'input':{'segments':segments}})
                annotations.append({'schema_version':'1.0','sample_id':sid,'review_status':'human_reviewed' if role!='test' else 'draft_pending_human_review','reviewed_by':'QA_TEST_ONLY' if role!='test' else None,
                    'units':[{'segment_id':s['id'],'text':s['text'],'label':label} for s,label in zip(segments,labels)] if role!='test' else []})
                entries.append({'sample_id':sid,'group_id':'g'+str(i),'role':role})
            for file,rows in [('dialogues.jsonl',dialogues),('annotations.jsonl',annotations)]:
                (data/file).write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n',encoding='utf-8')
            (data/'manifest.json').write_text(json.dumps({'purpose':'supervised_group_split','final_test_eligible':True,'samples':entries}),encoding='utf-8')
            command=[sys.executable,'-B',str(Path(__file__).resolve().parents[1]/'scripts/train_phase4_classifier.py'),'--data-dir',str(data),'--output-dir',str(directory/'models')]
            result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,0,result.stderr)
            artifact=json.loads(next((directory/'models').glob('*/classifier.json')).read_text(encoding='utf-8'))
            self.assertFalse(artifact['training']['draft_trained'])
            self.assertEqual(artifact['training']['train_sample_ids'],['QA_0'])
            self.assertEqual(artifact['training']['dev_sample_ids'],['QA_1'])
