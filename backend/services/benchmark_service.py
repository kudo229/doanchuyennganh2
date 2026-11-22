"""Explicit reference-based evaluation; no proxy score is a real-world test score."""
import json,re,unicodedata,hashlib
from collections import Counter
from pathlib import Path
from fastapi import HTTPException
from jiwer import process_words
from rouge_score.rouge_scorer import RougeScorer
from backend.models.meeting import Meeting
from backend.models.processing import ProcessJob,EvaluationRun
from backend.services.processing_service import require_phase56,now,dumps,job_payload

def tokens(text):return re.findall(r'\w+',unicodedata.normalize('NFC',text or '').casefold(),re.UNICODE)
def normal(text):return ' '.join(tokens(text))
class VietnameseTokenizer:
    def tokenize(self,text):return tokens(text)

def snapshot(db,meeting_id,run_id=None,need_summary=False):
    m=db.get(Meeting,meeting_id)
    if not m:raise HTTPException(404,'Không tìm thấy cuộc họp.')
    result={'transcript':' '.join(s.text for s in sorted(m.segments,key=lambda x:x.sequence_order)),
        'actions':[{'assignee':a.assignee,'task':a.task_description,'deadline':a.deadline_raw or (str(a.deadline_date) if a.deadline_date else '')} for a in m.action_items]}
    if need_summary:
        from backend.services.summary_service import get_meeting_summary_detail
        d=get_meeting_summary_detail(db,meeting_id,run_id)
        if hasattr(d,'model_dump'):d=d.model_dump()
        if d['is_stale']:raise HTTPException(409,'Bản tóm tắt đã cũ; tạo lại trước khi đánh giá.')
        result['summary']=d
    return result

def digest(value):return hashlib.sha256(dumps(value).encode('utf-8')).hexdigest()

def evaluate(db,meeting_id,req):
    require_phase56(db)
    s=snapshot(db,meeting_id,req.summary_run_id,req.reference_summary is not None)
    metrics={};run_id=None
    if req.reference_transcript is not None:
        ref=normal(req.reference_transcript)
        if not ref:raise HTTPException(422,'Bản chép lời chuẩn phải có chữ hoặc số.')
        w=process_words(ref,normal(s['transcript']))
        metrics['wer']={'value':w.wer,'substitutions':w.substitutions,'deletions':w.deletions,
            'insertions':w.insertions,'hits':w.hits,'reference_tokens':len(tokens(ref)),
            'tokenization':'NFC, chữ thường, bỏ dấu câu; đơn vị cách trắng (âm tiết tiếng Việt)'}
    if req.reference_summary is not None:
        candidate=s['summary'][req.summary_field+'_summary'];run_id=s['summary']['run_id']
        if not candidate:raise HTTPException(422,'Lần chạy này không có bản tóm tắt được chọn.')
        if not tokens(req.reference_summary):raise HTTPException(422,'Bản tóm tắt chuẩn phải có chữ hoặc số.')
        if max(len(tokens(candidate)),len(tokens(req.reference_summary)))>5000:
            raise HTTPException(422,'ROUGE-L giới hạn 5.000 đơn vị cách trắng cho mỗi bản.')
        scores=RougeScorer(['rouge1','rouge2','rougeL'],tokenizer=VietnameseTokenizer(),use_stemmer=False).score(req.reference_summary,candidate)
        metrics['rouge']={k:{'precision':v.precision,'recall':v.recall,'f1':v.fmeasure} for k,v in scores.items()}
        metrics['summary_field']=req.summary_field
    if req.reference_actions is not None:
        key=lambda a:tuple(normal(a.get(k)) for k in ('assignee','task','deadline'))
        predicted=Counter(key(a) for a in s['actions']);gold=Counter(key(a.model_dump()) for a in req.reference_actions)
        tp=sum((predicted&gold).values());np=sum(predicted.values());ng=sum(gold.values())
        p=tp/np if np else (1.0 if not ng else 0.0);r=tp/ng if ng else (1.0 if not np else 0.0)
        metrics['actions']={'precision':p,'recall':r,'f1':2*p*r/(p+r) if p+r else 0.0,
            'tp':tp,'fp':np-tp,'fn':ng-tp,'matching':'Khớp chính xác bộ (người, nội dung, hạn thô), sau chuẩn hóa; không đánh giá tương đương ngữ nghĩa.'}
    import uuid
    result={'metrics':metrics,'reference_scope':'user_declared_reviewed','reviewer':req.reviewer.strip(),
        'notice':'Bản chuẩn do người dùng xác nhận; điểm ROUGE không chứng minh không bịa thông tin.'}
    row=EvaluationRun(id=str(uuid.uuid4()),meeting_id=meeting_id,summary_run_id=run_id,
        reference_json=dumps(req.model_dump()),result_json=dumps(result),input_hash=digest(s),created_at=now())
    db.add(row);db.commit();return {'id':row.id,'meeting_id':meeting_id,'summary_run_id':run_id,**result}

def evaluations(db,meeting_id):
    require_phase56(db)
    if not db.get(Meeting,meeting_id):raise HTTPException(404,'Không tìm thấy cuộc họp.')
    rows=db.query(EvaluationRun).filter_by(meeting_id=meeting_id).order_by(EvaluationRun.created_at.desc()).limit(50).all()
    out=[]
    for row in rows:
        try:stale=digest(snapshot(db,meeting_id,row.summary_run_id,row.summary_run_id is not None))!=row.input_hash
        except HTTPException:stale=True
        out.append({'id':row.id,'meeting_id':meeting_id,'summary_run_id':row.summary_run_id,
            'created_at':row.created_at.isoformat()+'Z','is_stale':stale,**json.loads(row.result_json)})
    return out

def benchmark(db,user_id=None):
    require_phase56(db)
    path=Path(__file__).resolve().parents[2]/'experiments/phase6/classifier-benchmark.json'
    classifier=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'notice':'Chưa có báo cáo huấn luyện.'}
    query=db.query(ProcessJob).join(Meeting,Meeting.id==ProcessJob.meeting_id)
    if user_id is not None:query=query.filter(Meeting.user_id==user_id)
    jobs=query.order_by(ProcessJob.created_at.desc()).limit(100).all();performance=[]
    for job in jobs:
        value=job_payload(job);m=db.get(Meeting,job.meeting_id)
        measured=sum(t['seconds'] for t in value['timings'] if t['stage'] in ('normalize','asr','diarization','alignment','save'))
        value['audio_seconds']=m.duration_seconds
        value['rtf']=measured/m.duration_seconds if job.audio_processed and m.duration_seconds and job.status=='COMPLETED' else None
        value['rtf_scope']='Chuẩn hóa + ASR + tách người nói (nếu chọn) + ghép/lưu; không gồm NER/tóm tắt. Không so chế độ 1 người với tự động như cùng cấu hình.'
        performance.append(value)
    return {'classifier':classifier,'performance':performance,
        'notice':'WER/ROUGE/F1 công việc chỉ có sau khi nhập bản chuẩn ở từng cuộc họp. RTF nhỏ hơn 1 là nhanh hơn thời lượng âm thanh.'}
