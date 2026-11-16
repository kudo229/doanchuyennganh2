from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.core.config import DATABASE_URL

# Khởi tạo SQLAlchemy Engine với connection pool
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Tự kiểm tra và kết nối lại nếu rớt kết nối
    pool_recycle=3600    # Tái chế connection sau 1 giờ
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """Dependency cung cấp session kết nối CSDL cho Controller."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

