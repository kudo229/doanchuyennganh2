from fastapi import HTTPException
from sqlalchemy.orm import Session
from backend.models.user import User
from backend.schemas.auth_schemas import RegisterRequest, LoginRequest
from backend.core.security import hash_password, verify_password

def register_public_user(db: Session, req: RegisterRequest) -> dict:
    """
    Đăng ký tài khoản công khai:
    - BẮT BUỘC chỉ được quyền 'user'.
    - Tuyệt đối không thể tự đăng ký làm 'admin'.
    """
    # 1. Kiểm tra username đã tồn tại chưa
    existing = db.query(User).filter(User.username == req.username.strip()).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Tên đăng nhập '{req.username}' đã tồn tại, vui lòng chọn tên khác."
        )

    # 2. Chuẩn hóa giới tính
    gender = req.gender if req.gender in ("Nam", "Nữ", "Khác") else "Nam"

    # 3. Tạo tài khoản với role luôn là 'user'
    new_user = User(
        username=req.username.strip(),
        password_hash=hash_password(req.password),
        fullname=req.fullname.strip(),
        dob=req.dob,
        gender=gender,
        phone=req.phone.strip(),
        email=req.email.strip() if req.email else None,
        role="user"  # Khóa cứng quyền user
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {
            "status": "success",
            "message": "Đăng ký tài khoản thành công!",
            "data": {
                "id": new_user.id,
                "username": new_user.username,
                "fullname": new_user.fullname,
                "role": new_user.role,
                "phone": new_user.phone
            }
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi khi lưu người dùng: {str(e)}")


def authenticate_user(db: Session, req: LoginRequest) -> dict:
    """
    Xác thực đăng nhập và trả về dữ liệu phiên cùng role ('user' hoặc 'admin').
    """
    user = db.query(User).filter(User.username == req.username.strip()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Tên đăng nhập hoặc mật khẩu không chính xác."
        )

    return {
        "status": "success",
        "message": "Đăng nhập thành công!",
        "data": {
            "id": user.id,
            "username": user.username,
            "fullname": user.fullname,
            "role": user.role,
            "gender": user.gender,
            "dob": str(user.dob) if user.dob else None,
            "phone": user.phone,
            "email": user.email
        }
    }

