import sys, json, unittest, os
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from backend.nlp_summary.sentence_classifier import SentenceClassifier,LABELS
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.content_selector import near_duplicate,select_content,SelectorConfig
from backend.nlp_summary.extractive_minutes import render_extractive_minutes
from backend.schemas.meeting_schemas import SummarizeRequest
from backend.services import summary_service as service
from fastapi import HTTPException
import test_summary_lifecycle as lifecycle

class ClassicalSummaryTests(unittest.TestCase):
    setUp=lifecycle.SummaryLifecycleTests.setUp
    def test_learned_draft_still_blocked_without_flag(self):
        with patch.dict(os.environ,{'PHASE4_CLASSIFIER_JSON':str(ROOT/'models/phase4-classical/classifier.json')}):
            with self.assertRaises(HTTPException) as error:
                service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest(use_vit5=False,classifier_type='trained'))
        self.assertEqual(error.exception.status_code,409)
    def test_real_learned_extract_does_not_load_vit5_and_preserves_history(self):
        with patch.dict(os.environ,{'PHASE4_CLASSIFIER_JSON':str(ROOT/'models/phase4-classical/classifier.json')}),patch.object(service,'get_vit5_summarizer',side_effect=AssertionError('ViT5 must not load')),patch('backend.nlp_summary.content_selector.summarize_textrank',side_effect=AssertionError('TextRank must not run')):
            run=service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest(use_vit5=False,classifier_type='trained',allow_draft_classifier=True))
        stored=self.db.get(lifecycle.SummaryRun,run.run_id)
        self.assertLessEqual(len(stored.classifier_version),80)
        self.assertEqual(len(stored.classifier_version.split(':',1)[1]),64)
        self.assertIsNone(run.generated_summary)
        self.assertEqual(run.classifier_state,'experimental_draft')
        self.assertEqual(run.effective_method,'method_c_extractive_guided')
        self.assertTrue(run.source_units)
        self.assertIn('A:',run.display_summary)
        self.assertEqual(service.get_meeting_summary_detail(self.db,self.meeting.id).display_summary,run.display_summary)
    def test_dedup_protects_speaker_dates_negation(self):
        a=split_segments([dict(id=1,sequence_order=0,speaker='A',text='Nam gửi báo cáo trước ngày 20/11.',start=None,end=None)])[0]
        self.assertTrue(near_duplicate(a,a))
        for other in (replace(a,speaker='B'),replace(a,text='Nam gửi báo cáo trước ngày 21/11.'),replace(a,text='Nam chưa gửi báo cáo trước ngày 20/11.'),replace(a,text='Lan gửi báo cáo trước ngày 20/11.')):
            self.assertFalse(near_duplicate(a,other))
    def test_minutes_are_extractive_and_not_rewritten(self):
        selected=[dict(speaker='A',text='Nam gửi trước thứ Tư.',prediction={'label':'GIAO_VIEC'}),dict(speaker='B',text='Em đã hoàn thành khảo sát.',prediction={'label':'THAO_LUAN'})]
        out=render_extractive_minutes(selected)
        self.assertIn('Giao việc và thời hạn',out)
        self.assertIn('Tiến độ và nội dung trao đổi',out)
        for u in selected:self.assertIn(u['text'],out)
    def test_export_kinds_unigram_and_nonprobabilistic_svm(self):
        artifact=json.loads((ROOT/'models/phase4-classical/classifier.json').read_text(encoding='utf-8'))
        prediction=SentenceClassifier(artifact).predict('zzzzzz_unknown')
        self.assertEqual(sum(prediction['probabilities'].values()),1)
        if artifact['kind']=='tfidf_linear_svm':
            self.assertEqual(prediction['probability_kind'],'one_hot_margin_decision_not_calibrated')
        else:
            self.assertEqual(prediction['probability_kind'],'uncalibrated_model_probability')
        artifact['kind']='arbitrary_pickle'
        with self.assertRaises(ValueError):SentenceClassifier(artifact)
    def test_action_snapshot_compact_and_no_invented_date(self):
        selected=[dict(speaker='A',text='Nam gửi báo cáo trước ngày mai.',prediction={'label':'GIAO_VIEC'})]
        actions=[dict(assignee='Nam',task='Gửi báo cáo',deadline_raw='ngày mai')]*2
        out=render_extractive_minutes(selected,actions)
        self.assertEqual(out.count('• Nam:'),1)
        self.assertIn('ngày mai',out)
        self.assertNotIn('2026',out)
    def test_incomplete_action_snapshot_does_not_remove_uncovered_task(self):
        selected=[dict(speaker='A',text='Lan kiểm thử API trước ngày 25/11.',prediction={'label':'GIAO_VIEC'})]
        out=render_extractive_minutes(selected,[dict(assignee='Nam',task='Gửi báo cáo',deadline_raw='ngày mai')])
        self.assertIn(selected[0]['text'],out)

if __name__=='__main__':unittest.main()
