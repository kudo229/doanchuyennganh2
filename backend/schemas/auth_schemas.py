import re
from datetime import date
from typing import Optional
from pydantic import BaseModel, Field, field_validator

class RegisterRequest(BaseModel):
    """Schema xác thực dữ liệu khi người dùng đăng ký tài khoản (Khóa cứng quyền User)."""
    fullname: str = Field(..., min_length=2, max_length=255, description="Họ và tên")
    username: str = Field(..., min_length=3, max_length=100, description="Tên đăng nhập")
    password: str = Field(..., min_length=4, max_length=100, description="Mật khẩu")
    dob: Optional[date] = Field(None, description="Ngày tháng năm sinh")
    gender: str = Field("Nam", description="Giới tính: Nam, Nữ, Khác")
    phone: str = Field(..., description="Số điện thoại đúng 10 chữ số")
    email: Optional[str] = Field(None, max_length=255, description="Email (nếu có)")

    @field_validator("phone")
    @classmethod
    def validate_vietnamese_phone(cls, v: str) -> str:
        v = (v or "").strip()
        if not re.match(r"^0\d{9}$", v):
            raise ValueError(
                f"Số điện thoại phải có đúng 10 chữ số và bắt đầu bằng số 0 (ví dụ: 0987654321). Bạn hiện đang nhập: '{v}' ({len(v)} số)."
            )
        return v

class LoginRequest(BaseModel):
    """Schema xác thực dữ liệu đăng nhập."""
    username: str = Field(..., description="Tên đăng nhập")
    password: str = Field(..., description="Mật khẩu")
