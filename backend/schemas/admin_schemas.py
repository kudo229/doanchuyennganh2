import re
from datetime import date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator

class AdminCreateUserRequest(BaseModel):
    """Schema khi Admin thêm thành viên mới nội bộ."""
    fullname: str = Field(..., min_length=2, max_length=255)
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=4, max_length=100)
    dob: Optional[date] = None
    gender: str = "Nam"
    phone: str = Field(..., description="Số điện thoại đúng 10 chữ số")
    email: Optional[str] = None
    role: str = Field("user", description="Quyền hạn: 'user' hoặc 'admin'")

    @field_validator("phone")
    @classmethod
    def validate_vietnamese_phone(cls, v: str) -> str:
        v = (v or "").strip()
        if not re.match(r"^0\d{9}$", v):
            raise ValueError(
                f"Số điện thoại phải có đúng 10 chữ số và bắt đầu bằng số 0 (ví dụ: 0987654321). Bạn hiện đang nhập: '{v}' ({len(v)} số)."
            )
        return v
