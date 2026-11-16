from typing import Optional, List, Any
from pydantic import BaseModel

class SegmentItem(BaseModel):
    id: Optional[int] = None
    start: float
    end: float
    speaker: str
    text: str

class ActionItemModel(BaseModel):
    id: Optional[int] = None
    assignee: str
    task: str
    deadline_raw: Optional[str] = None
    deadline_date: Optional[str] = None
    status: str

class ActionItemCreateRequest(BaseModel):
    assignee: str = "Chưa phân công"
    task: str
    deadline_raw: Optional[str] = None
    deadline_date: Optional[str] = None
    status: str = "TODO"

class ActionItemUpdateRequest(BaseModel):
    assignee: Optional[str] = None
    task: Optional[str] = None
    deadline_raw: Optional[str] = None
    deadline_date: Optional[str] = None
    status: Optional[str] = None

class MeetingDetailData(BaseModel):
    id: int
    user_id: Optional[int]
    title: str
    filename: str
    duration_seconds: float
    status: str
    summary: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    segments: List[SegmentItem] = []
    actions: List[ActionItemModel] = []
