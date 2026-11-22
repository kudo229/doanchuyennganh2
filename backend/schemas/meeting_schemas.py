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

# Phase 4 contract; earlier phase request schemas remain unchanged.
from typing import Literal
from pydantic import Field, model_validator

class SummarizeRequest(BaseModel):
    method: Literal["method_a_textrank", "method_b_vit5", "method_c_guided"] = "method_c_guided"
    classifier_type: Literal["rules", "tfidf_lr", "trained"] = "rules"
    device: Literal["cpu", "cuda"] = "cpu"
    selection_budget: int = Field(default=192, ge=8, le=512)
    max_new_tokens: int = Field(default=128, ge=8, le=256)
    use_vit5: bool = True
    allow_fallback: bool = False
    allow_draft_classifier: bool = False

    @model_validator(mode="after")
    def check_generation(self):
        if self.method == "method_b_vit5" and not self.use_vit5:
            raise ValueError("method_b_vit5 requires use_vit5=true; choose TextRank explicitly")
        return self

class SummaryUpdateRequest(BaseModel):
    edited_summary: str = Field(min_length=1, max_length=100000)
    run_id: int = Field(gt=0)

class DecisionItemModel(BaseModel):
    id: Optional[str] = None
    segment_id: Optional[int] = None
    speaker: Optional[str] = None
    time_range: Optional[str] = None
    start: Optional[float] = None
    end: Optional[float] = None
    text: str
    confidence_warning: str = "Câu quyết định dự đoán cần xác nhận, chưa phân giải thay/hủy."

class SummaryDetailResponse(BaseModel):
    run_id: int
    meeting_id: int
    method: str
    requested_method: str
    effective_method: str
    is_fallback: bool = False
    fallback_reason: Optional[str] = None
    classifier_state: str
    model_name: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    display_summary: str
    generated_summary: Optional[str] = None
    edited_summary: Optional[str] = None
    effective_summary: str
    decisions: List[DecisionItemModel] = Field(default_factory=list)
    action_items: List[ActionItemModel] = Field(default_factory=list)
    source_units: List[dict] = Field(default_factory=list)
    metrics: dict = Field(default_factory=dict)
    requires_human_review: bool = True
    is_stale: bool = False
    stale_reason: Optional[str] = None
    grounding_check: Optional[dict] = None
    created_at: Optional[str] = None
