"""Phase 4 integration regressions; model faults here are explicitly simulated."""
from pathlib import Path
import sys
import os
from types import SimpleNamespace
from unittest.mock import patch
from unittest import TestCase
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine,text,inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend.core.database import Base,get_db
from backend.models.meeting import Meeting
from backend.models.transcript import TranscriptSegment,ActionItem
from backend.models.summary import SummaryRun,SummaryRevision
from backend.schemas.meeting_schemas import SummarizeRequest
from backend.services import summary_service as service
from backend.main import app
from scripts.migrate_phase4_summary import migrate


class FakeModel:
    config=SimpleNamespace(model_name='FAKE_TEST_MODEL',revision='test-only')
    def count_tokens(self,value):return len(value.split())+1
    def summarize(self,units):return {'summary':'Ngày 12/10 Trường Đại Học công bố kết quả.','test_only':True}


class SummaryLifecycleTests(TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite:///:memory:',connect_args={'check_same_thread':False},poolclass=StaticPool)
        Base.metadata.create_all(self.engine);self.Factory=sessionmaker(bind=self.engine);self.db=self.Factory()
        self.meeting=Meeting(title='QA fixture',audio_filename='fixture.wav',audio_path='unused',status='COMPLETED')
        self.db.add(self.meeting);self.db.flush()
        for i,t in enumerate(['Nhóm thống nhất dùng MySQL.','Nam kiểm tra trước ngày 20/11/2026.','Lịch thử nghiệm cần được xem lại.']):
            self.db.add(TranscriptSegment(meeting_id=self.meeting.id,sequence_order=i,speaker='A',text=t,start_time=i*5,end_time=i*5+4))
        self.db.add(ActionItem(meeting_id=self.meeting.id,assignee='Nam',task_description='Kiểm tra',deadline_raw='ngày mai',status='TODO'));self.db.commit()
        self.addCleanup(app.dependency_overrides.clear);self.addCleanup(self.engine.dispose);self.addCleanup(self.db.close)
    def extract(self):return service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest(use_vit5=False))

    def test_missing_model_fails_and_preserves_existing_summary(self):
        old=self.extract()
        with patch.object(service,'get_vit5_summarizer',side_effect=RuntimeError('missing')):
            with self.assertRaises(HTTPException) as error:service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest(method='method_b_vit5'))
        self.assertEqual(error.exception.status_code,503)
        self.assertEqual(self.db.query(SummaryRun).order_by(SummaryRun.id.desc()).first().status,'FAILED')
        self.assertEqual(service.get_meeting_summary_detail(self.db,self.meeting.id).run_id,old.run_id)
        self.assertEqual(self.db.get(Meeting,self.meeting.id).summary,old.display_summary)

    def test_explicit_fallback_reloads_with_actual_method(self):
        with patch.object(service,'get_vit5_summarizer',side_effect=RuntimeError('missing')):
            result=service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest(method='method_b_vit5',allow_fallback=True))
        reloaded=service.get_meeting_summary_detail(self.db,self.meeting.id)
        self.assertTrue(reloaded.is_fallback);self.assertEqual(reloaded.requested_method,'method_b_vit5')
        self.assertEqual(reloaded.effective_method,'method_a_textrank');self.assertIsNone(reloaded.generated_summary)
        self.assertTrue(reloaded.fallback_reason)

    def test_generation_failure_is_not_recorded_as_success(self):
        model=FakeModel();model.summarize=lambda units: (_ for _ in ()).throw(RuntimeError('simulated inference crash'))
        with patch.object(service,'get_vit5_summarizer',return_value=model):
            with self.assertRaises(HTTPException):service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest())
        self.assertEqual(self.db.query(SummaryRun).first().status,'FAILED')
        self.assertIsNone(self.db.get(Meeting,self.meeting.id).summary)

    def test_grounding_roundtrip_edits_and_history(self):
        with patch.object(service,'get_vit5_summarizer',return_value=FakeModel()):first=service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest())
        self.assertTrue(service.get_meeting_summary_detail(self.db,self.meeting.id).grounding_check['surface_flags_detected'])
        service.save_user_edited_summary(self.db,self.meeting.id,'Sửa lần một',first.run_id)
        service.save_user_edited_summary(self.db,self.meeting.id,'Sửa lần hai',first.run_id)
        self.assertEqual(self.db.query(SummaryRevision).count(),2)
        latest=self.extract()
        history=service.get_meeting_summary_detail(self.db,self.meeting.id,first.run_id)
        self.assertEqual(history.edited_summary,'Sửa lần hai');self.assertEqual(history.generated_summary,first.generated_summary)
        with self.assertRaises(HTTPException) as conflict:service.save_user_edited_summary(self.db,self.meeting.id,'Cũ',first.run_id)
        self.assertEqual(conflict.exception.status_code,409)
        self.assertEqual(service.get_meeting_summary_detail(self.db,self.meeting.id).run_id,latest.run_id)

    def test_stale_detects_times_and_raw_deadline_and_keeps_snapshot(self):
        first=self.extract();action=self.meeting.action_items[0];old_raw=action.deadline_raw
        action.deadline_raw='cuối tuần';self.db.commit()
        changed=service.get_meeting_summary_detail(self.db,self.meeting.id)
        self.assertTrue(changed.is_stale);self.assertEqual(changed.action_items[0].deadline_raw,old_raw)
        action.deadline_raw=old_raw;self.meeting.segments[0].start_time=0.5;self.db.commit()
        self.assertTrue(service.get_meeting_summary_detail(self.db,self.meeting.id).is_stale)
        self.assertEqual(service.get_meeting_summary_detail(self.db,self.meeting.id).source_units[0]['start'],0)

    def test_source_changed_during_generation_not_published(self):
        model=FakeModel()
        def change(units):
            self.meeting.segments[0].text='Đổi nguồn trong lúc chạy';self.db.commit()
            return {'summary':'Bản sinh từ nguồn cũ'}
        model.summarize=change
        with patch.object(service,'get_vit5_summarizer',return_value=model):result=service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest())
        self.assertTrue(result.is_stale);self.assertIsNone(self.meeting.summary)

    def test_duplicate_requests_conflict(self):
        with service.meeting_summary_lock(self.db,self.meeting.id):
            with self.assertRaises(HTTPException) as error:self.extract()
        self.assertEqual(error.exception.status_code,409)

    def test_draft_classifier_requires_explicit_permission(self):
        artifact=Path(__file__).resolve().parents[1]/'models/phase4-classical/classifier.json'
        with patch.dict(os.environ,{'PHASE4_CLASSIFIER_JSON':str(artifact)}):
            with self.assertRaises(HTTPException) as error:service.execute_meeting_summarization(self.db,self.meeting.id,SummarizeRequest(use_vit5=False,classifier_type='tfidf_lr'))
        self.assertEqual(error.exception.status_code,409)

    def test_api_validation_and_not_found(self):
        def override():
            with self.Factory() as db:yield db
        app.dependency_overrides[get_db]=override
        with TestClient(app) as client:
            for body in [{'method':'unknown'},{'selection_budget':0},{'max_new_tokens':100000},{'method':'method_b_vit5','use_vit5':False}]:
                self.assertEqual(client.post(f'/api/meetings/{self.meeting.id}/summarize',json=body).status_code,422)
            self.assertEqual(client.get('/api/meetings/99999/summary').status_code,404)
            self.assertEqual(client.put(f'/api/meetings/{self.meeting.id}/summary',json={'edited_summary':'x'}).status_code,422)

    def test_empty_and_no_run_errors(self):
        with self.assertRaises(HTTPException):service.save_user_edited_summary(self.db,self.meeting.id,'Edited without run')
        self.meeting.segments[0].text=' ';self.meeting.segments[1].text=' ';self.meeting.segments[2].text=' ';self.db.commit()
        with self.assertRaises(HTTPException) as error:self.extract()
        self.assertEqual(error.exception.status_code,400)

    def test_long_unicode_edit_preserved_without_overflowing_legacy_text(self):
        run=self.extract();value='đ'*40000
        service.save_user_edited_summary(self.db,self.meeting.id,value,run.run_id)
        saved=service.get_meeting_summary_detail(self.db,self.meeting.id)
        self.assertEqual(saved.edited_summary,value)
        self.assertLessEqual(len(self.meeting.summary.encode('utf-8')),60000)
        self.assertIn('Bản xem trước',self.meeting.summary)

    def test_additive_migration_is_idempotent(self):
        SummaryRevision.__table__.drop(self.engine);SummaryRun.__table__.drop(self.engine)
        plan=migrate(self.engine,False);self.assertTrue(plan['plan']);self.assertNotIn('summary_runs',inspect(self.engine).get_table_names())
        migrate(self.engine,True);self.assertEqual(migrate(self.engine,True)['plan'],[])
        self.assertEqual(self.db.query(Meeting).count(),1)
