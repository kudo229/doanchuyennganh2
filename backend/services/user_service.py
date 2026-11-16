from fastapi import HTTPException
from sqlalchemy.orm import Session
from backend.models.user import User
from backend.models.meeting import Meeting
from backend.schemas.admin_schemas import AdminCreateUserRequest
from backend.core.security import hash_password

def get_admin_dashboard_stats(db: Session) -> dict:
    """
    Thống kê tổng quan và danh sách tất cả tài khoản trong hệ thống cho Admin.
    """
    total_users = db.query(User).count()
    total_meetings = db.query(Meeting).count()
    completed_meetings = db.query(Meeting).filter(Meeting.status == "COMPLETED").count()
    processing_meetings = db.query(Meeting).filter(Meeting.status == "PROCESSING").count()

    users = db.query(User).order_by(User.id.desc()).all()
    user_list = [
        {
            "id": u.id,
            "username": u.username,
            "fullname": u.fullname,
            "dob": str(u.dob) if u.dob else None,
            "gender": u.gender,
            "phone": u.phone,
            "email": u.email,
            "role": u.role,
            "created_at": u.created_at.strftime("%d/%m/%Y %H:%M") if u.created_at else None,
            "total_meetings": len(u.meetings)
        }
        for u in users
    ]

    return {
        "status": "success",
        "data": {
            "stats": {
                "total_users": total_users,
                "total_meetings": total_meetings,
                "completed_meetings": completed_meetings,
                "processing_meetings": processing_meetings
            },
            "users": user_list
        }
    }


def create_user_by_admin(db: Session, req: AdminCreateUserRequest) -> dict:
    """
    Chỉ Admin mới có quyền thêm thành viên tại trang thống kê (được chọn role user hoặc admin).
    """
    existing = db.query(User).filter(User.username == req.username.strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tên đăng nhập đã tồn tại.")

    role = req.role if req.role in ("user", "admin") else "user"
    new_user = User(
        username=req.username.strip(),
        password_hash=hash_password(req.password),
        fullname=req.fullname.strip(),
        dob=req.dob,
        gender=req.gender if req.gender in ("Nam", "Nữ", "Khác") else "Nam",
        phone=req.phone.strip(),
        email=req.email.strip() if req.email else None,
        role=role
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return {
            "status": "success",
            "message": f"Tạo tài khoản {role} thành công!",
            "data": {"id": new_user.id}
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def delete_user_by_admin(db: Session, user_id: int) -> dict:
    """
    Chỉ Admin mới có quyền xóa thành viên (tài khoản 'admin' mặc định không thể xóa).
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
    
    if user.username == "admin":
        raise HTTPException(status_code=400, detail="Không thể xóa tài khoản Admin mặc định của hệ thống.")

    try:
        username = user.username
        db.delete(user)
        db.commit()
        return {
            "status": "success",
            "message": f"Đã xóa tài khoản {username} thành công."
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

