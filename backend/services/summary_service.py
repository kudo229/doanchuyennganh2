"""Phase 4: explicit methods, immutable runs, stale detection and edit history."""
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import threading
from fastapi import HTTPException
from sqlalchemy import text
from backend.models.meeting import Meeting
from backend.models.summary import SummaryRun, SummaryRevision
from backend.schemas.meeting_schemas import SummaryDetailResponse, DecisionItemModel, ActionItemModel
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.sentence_classifier import SentenceClassifier, predict_rules
from backend.nlp_summary.textrank import summarize_textrank, TextRankConfig
from backend.nlp_summary.content_selector import SelectorConfig, select_content
from backend.nlp_summary.grounding import display_policy
from backend.nlp_summary.extractive_minutes import render_extractive_minutes

_guard=threading.Lock()
_locks={}
_inference_lock=threading.RLock()

def _json(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",", ":"))

def _hash(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()

def _compat_text(value):
    """Keep legacy meetings.summary within MySQL TEXT; full text stays in run."""
    encoded=value.encode('utf-8')
    if len(encoded)<=60000:return value
    suffix='\n… [Bản xem trước; xem đầy đủ tại phần tóm tắt cuộc họp]'
    return encoded[:60000-len(suffix.encode('utf-8'))].decode('utf-8','ignore')+suffix

def _segments(meeting):
    return [{"id":s.id,"sequence_order":s.sequence_order,"speaker":s.speaker,"text":s.text,
             "start":s.start_time,"end":s.end_time} for s in sorted(meeting.segments,key=lambda s:(s.sequence_order,s.id))]

def _actions(meeting):
    return [{"id":a.id,"assignee":a.assignee,"task":a.task_description,"deadline_raw":a.deadline_raw,
             "deadline_date":str(a.deadline_date) if a.deadline_date else None,"status":a.status}
            for a in sorted(meeting.action_items,key=lambda a:a.id)]

def compute_transcript_hash(segments):
    return _hash([{"id":s.id,"order":s.sequence_order,"speaker":s.speaker,"text":s.text,
                   "start":s.start_time,"end":s.end_time} for s in sorted(segments,key=lambda s:(s.sequence_order,s.id))])

def compute_actions_hash(actions):
    return _hash([{"id":a.id,"assignee":a.assignee,"task":a.task_description,"deadline_raw":a.deadline_raw,
                   "deadline_date":str(a.deadline_date) if a.deadline_date else None,"status":a.status}
                  for a in sorted(actions,key=lambda a:a.id)])

@contextmanager
def meeting_summary_lock(db,meeting_id):
    engine=db.get_bind()
    if engine.dialect.name in ("mysql","mariadb"):
        conn=engine.connect();acquired=False
        key="p4:"+hashlib.sha256((str(engine.url.database)+":"+str(meeting_id)).encode()).hexdigest()[:50]
        try:
            acquired=conn.execute(text("SELECT GET_LOCK(:key, 0)"),{"key":key}).scalar()==1
            if not acquired:raise HTTPException(409,"Cuộc họp đang được tạo/sửa tóm tắt; hãy thử lại sau.")
            yield
        finally:
            if acquired:conn.execute(text("SELECT RELEASE_LOCK(:key)"),{"key":key})
            conn.close()
    else:
        with _guard:lock=_locks.setdefault((id(engine),meeting_id),threading.Lock())
        if not lock.acquire(blocking=False):raise HTTPException(409,"Cuộc họp đang được tạo/sửa tóm tắt.")
        try:yield
        finally:lock.release()

@lru_cache(maxsize=2)
def _loaded_model(cache,device,max_new_tokens):
    from backend.nlp_summary.vit5 import ViT5Config,ViT5Summarizer
    model=ViT5Summarizer(ViT5Config(cache_dir=cache,device=device,max_new_tokens=max_new_tokens,local_files_only=True))
    model.load()
    return model

def get_vit5_summarizer(cache_dir=None,device="cpu",max_new_tokens=128):
    with _inference_lock:return _loaded_model(cache_dir or os.getenv("PHASE4_MODEL_CACHE") or None,device,max_new_tokens)

def resolve_classifier_path():
    configured=os.getenv("PHASE4_CLASSIFIER_JSON")
    if not configured:
        bundled=Path(__file__).resolve().parents[2]/'models/phase4-classical/classifier.json'
        if bundled.is_file():return bundled
        raise HTTPException(503,"Chưa cấu hình PHASE4_CLASSIFIER_JSON.")
    candidate=Path(configured).expanduser()
    if not candidate.is_file():raise HTTPException(503,"Không tìm thấy artifact bộ phân loại đã cấu hình.")
    return candidate

def _meeting(db,meeting_id):
    meeting=db.query(Meeting).filter(Meeting.id==meeting_id).first()
    if not meeting:raise HTTPException(404,"Không tìm thấy cuộc họp.")
    return meeting

def _decode(value,default):
    try:return json.loads(value) if value else default
    except (ValueError,TypeError):return default

def _detail(meeting,run):
    reasons=[]
    if compute_transcript_hash(meeting.segments)!=run.input_hash:reasons.append("Kịch bản đối thoại đã bị thay đổi.")
    if run.action_items_hash and compute_actions_hash(meeting.action_items)!=run.action_items_hash:reasons.append("Danh sách công việc đã bị thay đổi.")
    metrics=_decode(run.metrics_json,{})
    return SummaryDetailResponse(run_id=run.id,meeting_id=meeting.id,method=run.method,
        requested_method=run.requested_method,effective_method=run.effective_method,is_fallback=run.is_fallback,
        fallback_reason=run.fallback_reason,classifier_state=run.classifier_state,model_name=run.model_name,
        status=run.status,error_message=run.error_message,display_summary=run.display_summary or "",
        generated_summary=run.generated_summary,edited_summary=run.edited_summary,
        effective_summary=run.edited_summary if run.edited_summary is not None else run.display_summary or "",
        decisions=[DecisionItemModel(**d) for d in _decode(run.decision_items_json,[])],
        action_items=[ActionItemModel(**a) for a in _decode(run.action_items_json,_actions(meeting))],
        source_units=_decode(run.source_units_json,[]),requires_human_review=True,is_stale=bool(reasons),
        stale_reason=" ".join(reasons) or None,grounding_check=metrics.get("grounding_check"),metrics=metrics,
        created_at=run.created_at.isoformat() if run.created_at else None)

def execute_meeting_summarization(db,meeting_id,req):
    with meeting_summary_lock(db,meeting_id):
        meeting=_meeting(db,meeting_id)
        if not meeting.segments:raise HTTPException(400,"Cuộc họp chưa có kịch bản đối thoại; hãy bóc băng trước.")
        try:units=split_segments(_segments(meeting))
        except ValueError as exc:raise HTTPException(400,str(exc)) from exc
        if not units:raise HTTPException(400,"Kịch bản không có câu nội dung hợp lệ.")
        actions=_actions(meeting)
        run=SummaryRun(meeting_id=meeting.id,method=req.method,requested_method=req.method,effective_method="pending",
            status="RUNNING",input_hash=compute_transcript_hash(meeting.segments),
            action_items_hash=compute_actions_hash(meeting.action_items),config_json=_json(req.model_dump()),
            action_items_json=_json(actions),requires_human_review=True)
        db.add(run);db.commit();db.refresh(run);run_id=run.id
        try:
            model=None;notes=[];run.classifier_state="not_used"
            if req.use_vit5 and req.method!="method_a_textrank":
                try:
                    model=get_vit5_summarizer(device=req.device,max_new_tokens=req.max_new_tokens)
                    if model is None:raise RuntimeError("model unavailable")
                except Exception as exc:
                    if not req.allow_fallback:raise HTTPException(503,"Không nạp được ViT5. Kiểm tra môi trường/cache; chưa tạo bản sinh.") from exc
                    run.is_fallback=True;notes.append("Không nạp được ViT5; dùng chế độ trích xuất dự phòng đã cho phép.")
            if model:run.model_name=model.config.model_name;run.model_revision=model.config.revision
            metrics={"count_unit":"vit5_token" if model else "whitespace_syllable"};decisions=[];generated=None
            if req.method=="method_a_textrank" or (req.method=="method_b_vit5" and model is None):
                result=summarize_textrank(units,TextRankConfig());display=result["summary"];selected=result["selected_units"]
                run.effective_method="method_a_textrank";metrics.update(result["diagnostics"])
            elif req.method=="method_b_vit5":
                with _inference_lock:result=model.summarize(units)
                generated=result["summary"];policy=display_policy(generated,units)
                display=policy["display_summary"];selected=[u.to_dict() for u in units];run.effective_method="method_b_vit5"
                metrics.update(generation=result,grounding_check=policy["grounding_check"])
            else:
                predictor=predict_rules;run.classifier_version="rules_v1";run.classifier_state="rules_unvalidated"
                if req.classifier_type in ("tfidf_lr","trained"):
                    path=resolve_classifier_path();classifier=SentenceClassifier.load(path)
                    draft=classifier.artifact.get("training",{}).get("draft_trained",True)
                    if draft and not req.allow_draft_classifier:raise HTTPException(409,"Classifier dùng nhãn nháp; cần cho phép rõ chế độ thử nghiệm.")
                    run.classifier_state="experimental_draft" if draft else "human_reviewed_training_not_quality_certified"
                    # VARCHAR(80): retain the full SHA256, use a bounded family prefix.
                    family={'tfidf_multinomial_lr':'lr','tfidf_linear_svm':'svm','tfidf_multinomial_nb':'nb'}[classifier.artifact['kind']]
                    run.classifier_version=family+":"+hashlib.sha256(path.read_bytes()).hexdigest();predictor=classifier.predict
                    training=classifier.artifact.get('training',{})
                    metrics['classifier']={'kind':classifier.artifact['kind'],
                        'candidate':training.get('candidate'),'draft_trained':training.get('draft_trained',True),
                        'train_units':sum(training.get('class_counts_train',{}).values()),
                        'dev_units':sum(training.get('class_counts_dev',{}).values()),
                        'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                counter=model.count_tokens if model else lambda value:len(value.split())
                selector_config=SelectorConfig(token_budget=req.selection_budget,
                    centrality_weight=0.0 if req.classifier_type=='trained' else 0.35)
                result=select_content(units,predictor,counter,actions,selector_config);selected=result["selected_units"]
                for unit in selected:
                    if unit["prediction"]["label"]=="QUYET_DINH":
                        start,end=unit["start"],unit["end"];stamp=lambda t:f"{int(t)//60:02d}:{int(t)%60:02d}"
                        decisions.append({"id":unit["unit_id"],"segment_id":unit["segment_id"],"speaker":unit["speaker"],"text":unit["text"],
                            "start":start,"end":end,"time_range":f"[{stamp(start)} - {stamp(end)}]" if start is not None else None,
                            "confidence_warning":"Câu quyết định dự đoán, cần xác nhận; chưa phân giải thay/hủy."})
                metrics.update(selected_token_count=result["selected_token_count"],selector_config=result["config"])
                if model:
                    with _inference_lock:generation=model.summarize(result["units"])
                    generated=generation["summary"];policy=display_policy(generated,result["units"])
                    display=policy["display_summary"];run.effective_method="method_c_guided_vit5"
                    metrics.update(generation=generation,grounding_check=policy["grounding_check"])
                else:display=render_extractive_minutes(selected,actions);run.effective_method="method_c_extractive_guided"
            run.status="COMPLETED";run.generated_summary=generated;run.display_summary=display;run.fallback_reason=" ".join(notes) or None
            run.source_units_json=_json(selected);run.source_unit_ids_json=_json([u["unit_id"] for u in selected])
            metrics['compatibility_preview']=_compat_text(display)!=display
            run.decision_items_json=_json(decisions);run.metrics_json=_json(metrics)
            with db.no_autoflush:
                db.expire(meeting,["segments","action_items"])
                unchanged=(compute_transcript_hash(meeting.segments)==run.input_hash and compute_actions_hash(meeting.action_items)==run.action_items_hash)
            if unchanged:meeting.summary=_compat_text(display)
            db.commit();db.refresh(run)
            return _detail(meeting,run)
        except Exception as exc:
            db.rollback();failed=db.get(SummaryRun,run_id)
            if failed:
                failed.status="FAILED";failed.error_message=str(exc.detail) if isinstance(exc,HTTPException) else "Lỗi xử lý tóm tắt: "+type(exc).__name__;db.commit()
            if isinstance(exc,HTTPException):raise exc
            raise HTTPException(503,f"Tạo tóm tắt thất bại (lần chạy #{run_id}); bản cũ được giữ nguyên.") from exc

def get_meeting_summary_detail(db,meeting_id,run_id=None):
    meeting=_meeting(db,meeting_id)
    query=db.query(SummaryRun).filter(SummaryRun.meeting_id==meeting_id,SummaryRun.status=="COMPLETED")
    if run_id is not None:query=query.filter(SummaryRun.id==run_id)
    run=query.order_by(SummaryRun.id.desc()).first()
    if not run:raise HTTPException(404,"Chưa có bản tóm tắt hoàn thành phù hợp.")
    return _detail(meeting,run)

def list_summary_runs(db,meeting_id):
    _meeting(db,meeting_id)
    return [{"run_id":r.id,"status":r.status,"requested_method":r.requested_method,"effective_method":r.effective_method,
             "is_fallback":r.is_fallback,"error_message":r.error_message,"has_edits":r.edited_summary is not None,
             "created_at":r.created_at.isoformat() if r.created_at else None}
            for r in db.query(SummaryRun).filter(SummaryRun.meeting_id==meeting_id).order_by(SummaryRun.id.desc()).limit(100)]

def save_user_edited_summary(db,meeting_id,edited_summary,run_id=None):
    clean=edited_summary.strip()
    if not clean:raise HTTPException(400,"Nội dung sửa không được rỗng.")
    with meeting_summary_lock(db,meeting_id):
        meeting=_meeting(db,meeting_id)
        latest=db.query(SummaryRun).filter(SummaryRun.meeting_id==meeting_id,SummaryRun.status=="COMPLETED").order_by(SummaryRun.id.desc()).first()
        if not latest:raise HTTPException(404,"Chưa có bản tóm tắt để sửa.")
        if run_id is not None and latest.id!=run_id:raise HTTPException(409,"Đã có bản mới hơn; tải lại trước khi lưu.")
        db.add(SummaryRevision(run_id=latest.id,previous_text=latest.edited_summary,new_text=clean))
        latest.edited_summary=clean;meeting.summary=_compat_text(clean);db.commit()
        return {"status":"success","message":"Đã lưu bản sửa, giữ nguyên bản sinh và lịch sử.",
                "data":{"meeting_id":meeting_id,"run_id":latest.id,"effective_summary":clean}}
