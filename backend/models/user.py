from sqlalchemy import Column, Integer, String, Enum, Date, DateTime, func
from sqlalchemy.orm import relationship
from backend.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    fullname = Column(String(255), nullable=False)
    dob = Column(Date, nullable=True)
    gender = Column(Enum("Nam", "Nữ", "Khác"), default="Nam", nullable=False)
    phone = Column(String(20), nullable=False)
    email = Column(String(255), nullable=True)
    role = Column(Enum("user", "admin"), default="user", nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    meetings = relationship("Meeting", back_populates="user")

