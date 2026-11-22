from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, Enum, DateTime, func
from sqlalchemy.orm import relationship
from backend.core.database import Base

class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), default="Cuộc họp mới", nullable=False)
    audio_filename = Column(String(255), nullable=False)
    audio_path = Column(String(500), nullable=False)
    duration_seconds = Column(Float, default=0.0)
    status = Column(Enum("UPLOADED", "PROCESSING", "COMPLETED", "FAILED"), default="UPLOADED", nullable=False)
    error_message = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="meetings")
    segments = relationship("TranscriptSegment", back_populates="meeting", cascade="all, delete-orphan")
    action_items = relationship("ActionItem", back_populates="meeting", cascade="all, delete-orphan")
    summary_runs = relationship("SummaryRun", back_populates="meeting", cascade="all, delete-orphan", order_by="desc(SummaryRun.id)")

