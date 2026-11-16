import hashlib
from backend.core.config import AUTH_SALT

def hash_password(password: str) -> str:
    """Băm mật khẩu kết hợp chuỗi salt bí mật bằng SHA-256."""
    salted = f"{AUTH_SALT}:{password}"
    return hashlib.sha256(salted.encode('utf-8')).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """So sánh mật khẩu gốc với chuỗi mã hóa lưu trong DB."""
    return hash_password(plain_password) == hashed_password

