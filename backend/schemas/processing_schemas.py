from typing import Literal,Optional
from pydantic import BaseModel,Field,model_validator
from backend.schemas.meeting_schemas import SummarizeRequest

class ProcessRequest(BaseModel):
    speaker_mode:Literal['auto','single']='auto'
    reuse_transcript:bool=True
    reuse_actions:bool=True
    model_size:Literal['tiny','base','small']='small'
    device:Literal['cpu','cuda']='cpu'
    summary:SummarizeRequest=Field(default_factory=lambda:SummarizeRequest(
        method='method_c_guided',classifier_type='trained',use_vit5=False))

class ReferenceAction(BaseModel):
    assignee:Optional[str]=None
    task:str=Field(min_length=1,max_length=2000)
    deadline:Optional[str]=Field(default=None,max_length=200)

class EvaluateRequest(BaseModel):
    reference_transcript:Optional[str]=Field(default=None,max_length=50000)
    reference_summary:Optional[str]=Field(default=None,max_length=20000)
    reference_actions:Optional[list[ReferenceAction]]=Field(default=None,max_length=1000)
    summary_run_id:Optional[int]=Field(default=None,gt=0)
    summary_field:Literal['effective','generated']='effective'
    references_confirmed:bool=False
    reviewer:str=Field(default='',max_length=150)

    @model_validator(mode='after')
    def validate_references(self):
        if all(x is None for x in (self.reference_transcript,self.reference_summary,self.reference_actions)):
            raise ValueError('Cần ít nhất một bản tham chiếu để đánh giá.')
        if not self.references_confirmed or not self.reviewer.strip():
            raise ValueError('Cần tên người đối chiếu và xác nhận đã kiểm tra bản tham chiếu.')
        for value in (self.reference_transcript,self.reference_summary):
            if value is not None and not value.strip():raise ValueError('Bản tham chiếu không được rỗng.')
        return self
