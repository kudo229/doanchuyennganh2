"""Local HTTP + DB tests. ASR faults are simulated; classifier/metrics/DOCX are real."""
import sys,json,unittest,tempfile
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine,inspect
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from docx import Document
from backend.core.database import Base,get_db
import backend.models
from backend.models.meeting import Meeting
from backend.models.transcript import TranscriptSegment,ActionItem
from backend.models.processing import ProcessJob
from backend.main import app
from backend.services import processing_service as jobs,summary_service as summaries
from backend.schemas.processing_schemas import ProcessRequest
from backend.schemas.meeting_schemas import SummarizeRequest
from scripts.migrate_phase56 import migrate

class Phase56Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.engine=create_engine('sqlite:///'+str(Path(self.temp.name)/'qa.db'),connect_args={'check_same_thread':False})
        Base.metadata.create_all(self.engine);self.factory=sessionmaker(bind=self.engine,expire_on_commit=False)
        self.db=self.factory();self.addCleanup(self.engine.dispose);self.addCleanup(self.db.close)
        self.meeting=Meeting(title='Kiểm thử cuộc họp tiếng Việt',audio_filename='fixture.wav',audio_path='unused',status='COMPLETED',duration_seconds=55)
        self.db.add(self.meeting);self.db.flush();self.id=self.meeting.id
        for i,text in enumerate(['Nhóm thống nhất dùng MySQL.','Thảo hoàn thiện kịch bản trước thứ tư.','Đã hoàn thành khảo sát khách hàng.']):
            self.db.add(TranscriptSegment(meeting_id=self.id,sequence_order=i,speaker='A',text=text,start_time=i*5,end_time=i*5+4))
        self.db.add(ActionItem(meeting_id=self.id,assignee='Thảo',task_description='Hoàn thiện kịch bản',deadline_raw='thứ tư',status='TODO'));self.db.commit()
        def dependency():
            with self.factory() as db:yield db
        app.dependency_overrides[get_db]=dependency;self.addCleanup(app.dependency_overrides.clear)
        self.client=TestClient(app)
    def request(self,**kwargs):
        return ProcessRequest(summary=SummarizeRequest(use_vit5=False,classifier_type='trained',allow_draft_classifier=True),**kwargs)
    def summary(self):return summaries.execute_meeting_summarization(self.db,self.id,self.request().summary)
    def test_schema_additive_idempotent(self):
        before=set(inspect(self.engine).get_table_names());result=migrate(self.engine,True)
        self.assertEqual(result['tables_to_create'],[]);self.assertEqual(before,set(inspect(self.engine).get_table_names()))
    def test_draft_guard_precedes_job_creation(self):
        r=self.client.post(f'/api/meetings/{self.id}/process',json={})
        self.assertEqual(r.status_code,409);self.assertEqual(self.db.query(ProcessJob).count(),0)
    def test_create_duplicate_cancel_http(self):
        with patch.object(jobs,'submit_job'):
            r=self.client.post(f'/api/meetings/{self.id}/process',json=self.request().model_dump());self.assertEqual(r.status_code,202,r.text)
            jid=r.json()['job_id'];self.assertEqual(self.client.post(f'/api/meetings/{self.id}/process',json=self.request().model_dump()).status_code,409)
        self.assertEqual(self.client.get('/api/process-jobs/'+jid).json()['status'],'QUEUED')
        self.assertEqual(self.client.post('/api/process-jobs/'+jid+'/cancel').json()['status'],'CANCELLED')
        jobs.start_job(self.db,self.id,self.request(),submit=False)
    def test_real_classifier_reuse_worker_and_docx_http(self):
        from backend.services import ai_service
        job=jobs.start_job(self.db,self.id,self.request(),submit=False)
        with patch.object(ai_service,'process_meeting_transcription',side_effect=AssertionError('must reuse transcript')),patch.object(ai_service,'extract_and_save_action_items',side_effect=AssertionError('must preserve edited actions')):
            jobs.run_job(job['job_id'],self.factory)
        result=jobs.get_job(self.db,job['job_id']);self.assertEqual(result['status'],'COMPLETED',result)
        self.assertFalse(result['audio_processed']);self.assertIsNotNone(result['summary_run_id'])
        r=self.client.get(f'/api/meetings/{self.id}/export.docx?include_transcript=true');self.assertEqual(r.status_code,200,r.text[:200] if r.status_code!=200 else '')
        document=Document(BytesIO(r.content));self.assertIn('BIÊN BẢN CUỘC HỌP',[p.text for p in document.paragraphs])
        self.assertIn('Thảo',document.tables[0].cell(1,0).text)
        b=self.client.get('/api/benchmark').json();self.assertIsNone(b['performance'][0]['rtf'])
    def test_references_required_and_known_wer(self):
        self.assertEqual(self.client.post(f'/api/meetings/{self.id}/evaluate',json={'reference_transcript':'một hai'}).status_code,422)
        with self.factory() as db:
            for s in db.query(TranscriptSegment):db.delete(s)
            db.add(TranscriptSegment(meeting_id=self.id,sequence_order=0,speaker='A',text='một ba',start_time=0,end_time=1));db.commit()
        r=self.client.post(f'/api/meetings/{self.id}/evaluate',json={'reference_transcript':'Một hai!','reviewer':'QA fixture','references_confirmed':True})
        self.assertEqual(r.status_code,201,r.text);w=r.json()['metrics']['wer'];self.assertEqual(w['value'],0.5);self.assertEqual(w['substitutions'],1)
        with self.factory() as db:db.query(TranscriptSegment).first().text='Đổi nguồn';db.commit()
        self.assertTrue(self.client.get(f'/api/meetings/{self.id}/evaluations').json()['data'][0]['is_stale'])
    def test_rouge_vietnamese_actions_and_missing_reference_not_scored(self):
        detail=self.summary();req={'reference_summary':detail.effective_summary,'reference_actions':[{'assignee':'Thảo','task':'Hoàn thiện kịch bản','deadline':'thứ tư'}],
            'reviewer':'QA fixture','references_confirmed':True}
        r=self.client.post(f'/api/meetings/{self.id}/evaluate',json=req);self.assertEqual(r.status_code,201,r.text)
        m=r.json()['metrics'];self.assertNotIn('wer',m);self.assertEqual(m['rouge']['rougeL']['f1'],1);self.assertEqual(m['actions']['f1'],1)
    def test_stale_export_guard_and_historical_optin(self):
        run=self.summary();self.db.query(TranscriptSegment).first().text='Nội dung đã sửa';self.db.commit()
        self.assertEqual(self.client.get(f'/api/meetings/{self.id}/export.docx').status_code,409)
        self.assertEqual(self.client.get(f'/api/meetings/{self.id}/export.docx?allow_stale=true').status_code,200)
        self.assertEqual(self.client.post(f'/api/meetings/{self.id}/evaluate',json={'reference_summary':'chuẩn','reviewer':'QA','references_confirmed':True}).status_code,409)
    def test_abandoned_lease_recovery(self):
        value=jobs.start_job(self.db,self.id,self.request(),submit=False);row=self.db.get(ProcessJob,value['job_id']);row.updated_at=jobs.now()-timedelta(minutes=3);self.db.commit()
        self.assertEqual(jobs.get_job(self.db,row.id)['status'],'INTERRUPTED')
        jobs.start_job(self.db,self.id,self.request(),submit=False)
    def test_worker_failure_and_retry(self):
        from backend.services import ai_service
        value=jobs.start_job(self.db,self.id,self.request(reuse_transcript=False),submit=False)
        with patch.object(ai_service,'process_meeting_transcription',side_effect=RuntimeError('simulated ASR failure')):jobs.run_job(value['job_id'],self.factory)
        result=jobs.get_job(self.db,value['job_id']);self.assertEqual(result['status'],'FAILED');self.assertIsNone(self.db.get(ProcessJob,value['job_id']).active_meeting_id)
        self.assertEqual(len(self.db.get(Meeting,self.id).segments),3)
    def test_cooperative_cancel_before_next_stage(self):
        from backend.services import ai_service
        value=jobs.start_job(self.db,self.id,self.request(reuse_transcript=False),submit=False)
        def simulated(db,meeting_id,**kw):
            jobs.cancel_job(self.db,value['job_id']);kw['progress_callback']('asr','test cancellation')
        with patch.object(ai_service,'process_meeting_transcription',side_effect=simulated),patch.object(ai_service,'extract_and_save_action_items',side_effect=AssertionError('cancelled')):jobs.run_job(value['job_id'],self.factory)
        self.assertEqual(jobs.get_job(self.db,value['job_id'])['status'],'CANCELLED')
    def test_single_speaker_bypasses_diarization(self):
        from backend.services import ai_service
        path=Path(self.temp.name)/'audio.wav';path.write_bytes(b'fixture')
        self.meeting.audio_path=str(path);self.db.commit()
        callbacks=[]
        with patch.object(ai_service,'convert_to_wav_16k_mono',return_value=path),patch.object(ai_service,'get_audio_duration',return_value=2),patch.object(ai_service,'speech_to_text',return_value={'segments':[{'start':0,'end':2,'text':'Xin chào.'}]}),patch.object(ai_service,'speaker_diarization',side_effect=AssertionError('must bypass pyannote')):
            result=ai_service.process_meeting_transcription(self.db,self.id,speaker_mode='single',progress_callback=lambda s,m:callbacks.append(s))
        self.assertEqual(result['data']['num_speakers'],1);self.assertIn('asr',callbacks);self.assertEqual(result['data']['total_segments'],1)
    def test_cpu_lock_blocks_manual_route(self):
        with jobs.manual_ai_slot():r=self.client.post(f'/api/meetings/{self.id}/transcribe')
        self.assertEqual(r.status_code,409)

if __name__=='__main__':unittest.main(verbosity=2)
