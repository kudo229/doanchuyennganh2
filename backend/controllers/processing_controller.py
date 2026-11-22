from fastapi import APIRouter,Depends,Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.schemas.processing_schemas import ProcessRequest,EvaluateRequest
from backend.services import processing_service as jobs
from backend.services import benchmark_service as metrics

router=APIRouter(tags=['Phần 5–6: Pipeline, Word và đánh giá'])

@router.post('/api/meetings/{meeting_id}/process',status_code=202)
def process(meeting_id:int,req:ProcessRequest,db:Session=Depends(get_db)):
    return jobs.start_job(db,meeting_id,req)

@router.get('/api/process-jobs/{job_id}')
def job(job_id:str,db:Session=Depends(get_db)):return jobs.get_job(db,job_id)

@router.get('/api/meetings/{meeting_id}/process-jobs')
def latest(meeting_id:int,db:Session=Depends(get_db)):return jobs.latest_job(db,meeting_id)

@router.post('/api/process-jobs/{job_id}/cancel')
def cancel(job_id:str,db:Session=Depends(get_db)):return jobs.cancel_job(db,job_id)

@router.get('/api/meetings/{meeting_id}/export.docx')
def export(meeting_id:int,run_id:int|None=Query(None,gt=0),include_transcript:bool=False,allow_stale:bool=False,db:Session=Depends(get_db)):
    from backend.services.export_service import export_docx
    data,version=export_docx(db,meeting_id,run_id,include_transcript,allow_stale)
    return StreamingResponse(data,media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        headers={'Content-Disposition':f'attachment; filename="meeting-{meeting_id}-run-{version}.docx"'})

@router.get('/api/benchmark')
def benchmark(user_id:int|None=Query(None,gt=0),db:Session=Depends(get_db)):
    return metrics.benchmark(db,user_id)

@router.post('/api/meetings/{meeting_id}/evaluate',status_code=201)
def evaluate(meeting_id:int,req:EvaluateRequest,db:Session=Depends(get_db)):
    return metrics.evaluate(db,meeting_id,req)

@router.get('/api/meetings/{meeting_id}/evaluations')
def evaluations(meeting_id:int,db:Session=Depends(get_db)):return {'data':metrics.evaluations(db,meeting_id)}
