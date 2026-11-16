from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.schemas.auth_schemas import RegisterRequest, LoginRequest
from backend.services.auth_service import register_public_user, authenticate_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", summary="Đăng ký tài khoản người dùng mới (chỉ quyền user)")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """
    Tiếp nhận đăng ký từ công chúng:
    - Bắt buộc lưu với quyền 'user'.
    - Không cho phép tự tạo quyền admin.
    """
    return register_public_user(db, req)

@router.post("/login", summary="Đăng nhập hệ thống")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """
    Xác thực đăng nhập và trả về thông tin user cùng role ('user' hoặc 'admin').
    """
    return authenticate_user(db, req)

