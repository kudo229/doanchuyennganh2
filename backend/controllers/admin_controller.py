from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.schemas.admin_schemas import AdminCreateUserRequest
from backend.services.user_service import (
    get_admin_dashboard_stats,
    create_user_by_admin,
    delete_user_by_admin
)

router = APIRouter(prefix="/api/admin", tags=["Admin Management"])

@router.get("/stats", summary="Lấy thống kê hệ thống và danh sách người dùng")
def get_stats(db: Session = Depends(get_db)):
    """
    Dành riêng cho Admin Dashboard: số lượng user, cuộc họp và danh sách tài khoản.
    """
    return get_admin_dashboard_stats(db)

@router.post("/users", summary="Admin tạo tài khoản mới (user hoặc admin)")
def create_user(req: AdminCreateUserRequest, db: Session = Depends(get_db)):
    """
    Chỉ Admin mới có quyền tạo thêm tài khoản từ trang thống kê.
    """
    return create_user_by_admin(db, req)

@router.delete("/users/{user_id}", summary="Admin xóa tài khoản người dùng")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """
    Chỉ Admin mới có quyền xóa tài khoản (tài khoản admin mặc định không thể xóa).
    """
    return delete_user_by_admin(db, user_id)

