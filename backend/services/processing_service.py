"""Durable job state, one local AI worker, independent DB sessions and leases."""
import json,uuid,threading,time,os,platform
from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException
from backend.models.meeting import Meeting
from backend.models.processing import ProcessJob,EvaluationRun
from backend.schemas.processing_schemas import ProcessRequest

AI_LOCK=threading.Lock()
_executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='meeting-ai')
_handles={};_handles_lock=threading.Lock()
ACTIVE=('QUEUED','RUNNING')
def now():return datetime.now(timezone.utc).replace(tzinfo=None)
def dumps(value):return json.dumps(value,ensure_ascii=False,default=str)

def require_phase56(db):
    inspector=inspect(db.get_bind())
    if not all(inspector.has_table(t) for t in ('process_jobs','evaluation_runs')):
        raise HTTPException(503,'Chưa tạo bảng phần 5–6; chạy scripts/migrate_phase56.py --apply.')

@contextmanager
def manual_ai_slot():
    if not AI_LOCK.acquire(blocking=False):raise HTTPException(409,'Máy đang xử lý một tác vụ AI; chờ tác vụ đó hoàn thành.')
    try:yield
    finally:AI_LOCK.release()

def recover_abandoned(db):
    rows=db.query(ProcessJob).filter(ProcessJob.status.in_(ACTIVE),ProcessJob.updated_at<now()-timedelta(seconds=120)).all()
    for job in rows:
        job.status='INTERRUPTED';job.active_meeting_id=None;job.completed_at=now()
        job.error_message='Tiến trình xử lý đã ngắt hoặc mất kết nối; có thể chạy lại và dùng phần đã lưu.'
    if rows:db.commit()

def job_payload(job):
    config=json.loads(job.config_json)
    return {'job_id':job.id,'meeting_id':job.meeting_id,'status':job.status,'stage':job.stage,
        'progress':job.progress,'progress_kind':'stage_milestone_not_time_estimate','message':job.message,
        'error_message':job.error_message,'summary_run_id':job.summary_run_id,
        'speaker_mode':config['speaker_mode'],'runtime':config.get('_runtime'),'audio_processed':job.audio_processed,
        'timings':json.loads(job.timings_json or '[]'),'elapsed_seconds':job.elapsed_seconds,
        'created_at':job.created_at.isoformat()+'Z','started_at':job.started_at.isoformat()+'Z' if job.started_at else None,
        'completed_at':job.completed_at.isoformat()+'Z' if job.completed_at else None,'cancel_requested':job.cancel_requested}

def start_job(db,meeting_id,req,submit=True):
    require_phase56(db);recover_abandoned(db)
    meeting=db.get(Meeting,meeting_id)
    if not meeting:raise HTTPException(404,'Không tìm thấy cuộc họp.')
    if db.query(ProcessJob).filter(ProcessJob.active_meeting_id==meeting_id).first():
        raise HTTPException(409,'Cuộc họp đã có tác vụ đang chạy; mở lại tiến độ thay vì chạy thêm.')
    # Refuse missing/draft artifacts before spending time on ASR.
    if req.summary.method=='method_c_guided' and req.summary.classifier_type in ('trained','tfidf_lr'):
        from backend.nlp_summary.sentence_classifier import SentenceClassifier
        from backend.services.summary_service import resolve_classifier_path
        try:classifier=SentenceClassifier.load(resolve_classifier_path())
        except (OSError,ValueError,KeyError) as exc:
            raise HTTPException(503,'Chưa có classifier hợp lệ; kiểm tra đường dẫn mô hình trước khi chạy.') from exc
        if classifier.artifact.get('training',{}).get('draft_trained',True) and not req.summary.allow_draft_classifier:
            raise HTTPException(409,'Model đang dùng nhãn nháp; cần bật cho phép thử mô hình này.')
    config=req.model_dump();config['_runtime']={'python':platform.python_version(),'system':platform.system(),
        'device':req.device,'asr_model':req.model_size,'torch_cpu_threads':max(1,int(os.getenv('MEETING_AI_CPU_THREADS','4')))}
    job=ProcessJob(id=str(uuid.uuid4()),meeting_id=meeting_id,active_meeting_id=meeting_id,
        status='QUEUED',stage='queued',progress=0,message='Đang chờ máy xử lý.',config_json=dumps(config),
        timings_json='[]',created_at=now(),updated_at=now())
    db.add(job)
    try:db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Cuộc họp đã được đưa vào hàng đợi.')
    db.refresh(job);payload=job_payload(job)
    if submit:submit_job(job.id,sessionmaker(bind=db.get_bind(),expire_on_commit=False))
    return payload

def get_job(db,job_id):
    require_phase56(db);recover_abandoned(db)
    job=db.get(ProcessJob,job_id)
    if not job:raise HTTPException(404,'Không tìm thấy tác vụ.')
    db.refresh(job);return job_payload(job)

def latest_job(db,meeting_id):
    require_phase56(db);recover_abandoned(db)
    if not db.get(Meeting,meeting_id):raise HTTPException(404,'Không tìm thấy cuộc họp.')
    job=db.query(ProcessJob).filter_by(meeting_id=meeting_id).order_by(ProcessJob.created_at.desc()).first()
    return {'data':job_payload(job) if job else None}

def cancel_job(db,job_id):
    require_phase56(db);job=db.get(ProcessJob,job_id)
    if not job:raise HTTPException(404,'Không tìm thấy tác vụ.')
    if job.status in ACTIVE:
        job.cancel_requested=True;job.message='Đã yêu cầu dừng; mô hình sẽ dừng ở ranh giới bước xử lý.'
        if job.status=='QUEUED':
            job.status='CANCELLED';job.active_meeting_id=None;job.completed_at=now()
        job.updated_at=now();db.commit()
    return job_payload(job)

def submit_job(job_id,factory):
    event=threading.Event()
    with _handles_lock:_handles[job_id]=event
    def heartbeat():
        while not event.wait(10):
            try:
                with factory() as db:
                    db.query(ProcessJob).filter(ProcessJob.id==job_id,ProcessJob.status.in_(ACTIVE)).update({'updated_at':now()})
                    db.commit()
            except Exception:pass # Lease recovery handles a dead/unreachable worker.
    threading.Thread(target=heartbeat,daemon=True,name='meeting-job-lease').start()
    def execute():
        try:run_job(job_id,factory)
        finally:
            event.set()
            with _handles_lock:_handles.pop(job_id,None)
    _executor.submit(execute)

class Cancelled(Exception):pass

def run_job(job_id,factory):
    timings=[];last_stage=None;tick=None;started=time.perf_counter()
    def check():
        with factory() as s:
            job=s.get(ProcessJob,job_id)
            if not job or job.cancel_requested or job.status not in ACTIVE:raise Cancelled()
    def update(stage,progress,message):
        nonlocal last_stage,tick
        check();stamp=time.perf_counter()
        if last_stage is not None and last_stage!=stage:
            timings.append({'stage':last_stage,'seconds':round(stamp-tick,4)})
        if stage!=last_stage:last_stage=stage;tick=stamp
        with factory() as s:
            job=s.get(ProcessJob,job_id);job.stage=stage;job.progress=progress;job.message=message
            job.timings_json=dumps(timings);job.updated_at=now();s.commit()
    def callback(stage,message):
        progress={'normalize':5,'asr':15,'diarization':60,'alignment':78,'save':82}.get(stage,10)
        update(stage,progress,message)
    try:
        with factory() as s:
            job=s.get(ProcessJob,job_id)
            if not job or job.status!='QUEUED':return
            req=ProcessRequest.model_validate_json(job.config_json);meeting_id=job.meeting_id
            job.status='RUNNING';job.started_at=now();job.updated_at=now();s.commit()
        update('waiting_for_cpu',0,'Đang chờ tài nguyên AI trên máy.')
        with AI_LOCK:
            check()
            from backend.services.ai_service import process_meeting_transcription,extract_and_save_action_items
            from backend.services.summary_service import execute_meeting_summarization
            with factory() as db:
                meeting=db.get(Meeting,meeting_id)
                reused=bool(req.reuse_transcript and meeting.segments)
                if reused:update('transcript_reused',83,'Dùng lại hội thoại đã lưu; không bóc băng lại.')
                else:
                    process_meeting_transcription(db,meeting_id,model_size=req.model_size,device=req.device,
                        speaker_mode=req.speaker_mode,progress_callback=callback)
                    with factory() as s:
                        job=s.get(ProcessJob,job_id);job.audio_processed=True;s.commit()
                db.expire_all();meeting=db.get(Meeting,meeting_id)
                check()
                if reused and req.reuse_actions and meeting.action_items:
                    update('actions_reused',90,'Giữ các công việc hiện có, gồm bản đã chỉnh sửa.')
                else:
                    update('extract_actions',86,'Đang trích người phụ trách, công việc và thời hạn.')
                    extract_and_save_action_items(db,meeting_id,device=req.device)
                update('summarize',94,'Đang phân loại câu và tạo bản tóm tắt.')
                summary_req=req.summary.model_copy(update={'device':req.device})
                result=execute_meeting_summarization(db,meeting_id,summary_req)
                update('finalize',99,'Đang lưu kết quả và thời gian xử lý.')
                with factory() as s:
                    job=s.get(ProcessJob,job_id);job.summary_run_id=result.run_id;s.commit()
        status='COMPLETED';error=None;message='Đã hoàn thành toàn bộ quy trình; hãy kiểm tra biên bản trước khi xuất.'
    except Cancelled:
        status='CANCELLED';error=None;message='Đã dừng tác vụ; phần dữ liệu đã lưu vẫn được giữ.'
    except Exception as exc:
        with factory() as s:
            cancelled=s.get(ProcessJob,job_id).cancel_requested
        status='CANCELLED' if cancelled else 'FAILED'
        # Do not return SQL parameters/connection strings from database errors.
        error=str(exc.detail) if isinstance(exc,HTTPException) else 'Lỗi '+type(exc).__name__+'; xem log backend để chẩn đoán.'
        message='Tác vụ dừng ở bước đang hiển thị; dữ liệu đã hoàn thành vẫn được giữ.'
        import logging;logging.getLogger(__name__).exception('Pipeline job %s failed',job_id)
        if cancelled:error=None;message='Đã dừng tác vụ theo yêu cầu; phần đã lưu vẫn được giữ.'
    if last_stage is not None:timings.append({'stage':last_stage,'seconds':round(time.perf_counter()-tick,4)})
    with factory() as s:
        job=s.get(ProcessJob,job_id)
        if not job:return
        job.status=status;job.message=message;job.error_message=error;job.active_meeting_id=None
        job.completed_at=now();job.updated_at=now();job.elapsed_seconds=round(time.perf_counter()-started,4)
        job.timings_json=dumps(timings)
        if status=='COMPLETED':job.stage='completed';job.progress=100
        s.commit()
