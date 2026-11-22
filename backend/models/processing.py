"""Additive phase 5/6 state; never changes earlier meeting schemas."""
from sqlalchemy import Column,Integer,String,DateTime,Float,ForeignKey,Boolean,Text
from sqlalchemy.dialects.mysql import LONGTEXT
from backend.core.database import Base

LargeText=Text().with_variant(LONGTEXT(),'mysql')

class ProcessJob(Base):
    __tablename__='process_jobs'
    id=Column(String(36),primary_key=True)
    meeting_id=Column(Integer,ForeignKey('meetings.id',ondelete='CASCADE'),nullable=False,index=True)
    # Unique while queued/running, NULL after completion/failure: cross-worker guard.
    active_meeting_id=Column(Integer,unique=True,nullable=True)
    status=Column(String(24),nullable=False,default='QUEUED',index=True)
    stage=Column(String(32),nullable=False,default='queued')
    progress=Column(Integer,nullable=False,default=0)
    message=Column(Text,nullable=True)
    error_message=Column(Text,nullable=True)
    config_json=Column(LargeText,nullable=False)
    timings_json=Column(LargeText,nullable=True)
    summary_run_id=Column(Integer,nullable=True)
    cancel_requested=Column(Boolean,nullable=False,default=False)
    audio_processed=Column(Boolean,nullable=False,default=False)
    created_at=Column(DateTime,nullable=False)
    updated_at=Column(DateTime,nullable=False)
    started_at=Column(DateTime,nullable=True)
    completed_at=Column(DateTime,nullable=True)
    elapsed_seconds=Column(Float,nullable=True)

class EvaluationRun(Base):
    __tablename__='evaluation_runs'
    id=Column(String(36),primary_key=True)
    meeting_id=Column(Integer,ForeignKey('meetings.id',ondelete='CASCADE'),nullable=False,index=True)
    summary_run_id=Column(Integer,nullable=True)
    reference_json=Column(LargeText,nullable=False)
    result_json=Column(LargeText,nullable=False)
    input_hash=Column(String(64),nullable=False)
    created_at=Column(DateTime,nullable=False)
