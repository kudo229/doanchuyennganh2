from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, Enum, Date, DateTime, func
from sqlalchemy.orm import relationship
from backend.core.database import Base

class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    speaker = Column(String(50), default="Người nói A", nullable=False)
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    text = Column(Text, nullable=False)
    sequence_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

    meeting = relationship("Meeting", back_populates="segments")

class ActionItem(Base):
    __tablename__ = "action_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    assignee = Column(String(100), default="Chưa phân công", nullable=False)
    task_description = Column(Text, nullable=False)
    deadline_raw = Column(String(255), nullable=True)
    deadline_date = Column(Date, nullable=True)
    status = Column(Enum("TODO", "IN_PROGRESS", "DONE"), default="TODO", nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    meeting = relationship("Meeting", back_populates="action_items")

