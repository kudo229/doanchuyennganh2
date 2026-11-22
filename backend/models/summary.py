from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, Enum, DateTime, func
from sqlalchemy.orm import relationship
from backend.core.database import Base
from sqlalchemy.dialects.mysql import LONGTEXT

LargeText = Text().with_variant(LONGTEXT(), "mysql")


class SummaryRun(Base):
    __tablename__ = "summary_runs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    method = Column(String(50), default="method_c_guided", nullable=False)
    requested_method = Column(String(50), default="method_c_guided", nullable=False)
    effective_method = Column(String(50), default="method_c_guided", nullable=False)
    is_fallback = Column(Boolean, default=False, nullable=False)
    fallback_reason = Column(Text, nullable=True)
    classifier_state = Column(String(50), default="experimental_draft", nullable=False)
    model_name = Column(String(150), nullable=True)
    model_revision = Column(String(80), nullable=True)
    classifier_version = Column(String(80), nullable=True)
    config_json = Column(LargeText, nullable=True)
    input_hash = Column(String(64), nullable=False)
    action_items_hash = Column(String(64), nullable=True)
    status = Column(Enum("RUNNING", "COMPLETED", "FAILED", "STALE", name="summary_status_enum"), default="COMPLETED", nullable=False)
    error_message = Column(Text, nullable=True)
    generated_summary = Column(LargeText, nullable=True)
    display_summary = Column(LargeText, nullable=True)
    edited_summary = Column(LargeText, nullable=True)
    decision_items_json = Column(LargeText, nullable=True)
    source_units_json = Column(LargeText, nullable=True)
    action_items_json = Column(LargeText, nullable=True)
    source_unit_ids_json = Column(LargeText, nullable=True)
    metrics_json = Column(LargeText, nullable=True)
    requires_human_review = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    meeting = relationship("Meeting", back_populates="summary_runs")


class SummaryRevision(Base):
    __tablename__ = "summary_revisions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("summary_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_text = Column(LargeText, nullable=True)
    new_text = Column(LargeText, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
