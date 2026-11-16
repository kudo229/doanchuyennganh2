import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

from backend.models.user import User
from backend.models.meeting import Meeting
from backend.models.transcript import ActionItem
from backend.schemas.meeting_schemas import ActionItemCreateRequest, ActionItemUpdateRequest
from backend.core.config import STORAGE_DIR, ALLOWED_AUDIO_EXTENSIONS

def save_uploaded_audio(db: Session, file: UploadFile, user_id: Optional[int] = None) -> dict:
    """
    Tiếp nhận file âm thanh, gắn với user_id và lưu vào thư mục riêng:
    backend/storage/<tên_user>/<tên_file>
    """
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Định dạng file không được hỗ trợ ({file_ext}). Chỉ chấp nhận: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )
    
    # 1. Xác định tên thư mục riêng cho từng user
    if user_id:
        user = db.query(User).filter(User.id == user_id).first()
        folder_name = user.username if user else f"user_{user_id}"
    else:
        folder_name = "guest"

    safe_folder_name = "".join(c for c in folder_name if c.isalnum() or c in ("-", "_")).strip() or "guest"
    user_storage_dir = STORAGE_DIR / safe_folder_name
    user_storage_dir.mkdir(parents=True, exist_ok=True)

    # 2. Xử lý tên file gốc & chống ghi đè nếu file đã tồn tại
    original_stem = Path(file.filename).stem
    destination_path = user_storage_dir / file.filename
    if destination_path.exists():
        destination_path = user_storage_dir / f"{original_stem}_{uuid.uuid4().hex[:6]}{file_ext}"

    try:
        with open(destination_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        file_size_bytes = os.path.getsize(destination_path)
        file_size_mb = round(file_size_bytes / (1024 * 1024), 2)

        meeting = Meeting(
            user_id=user_id,
            title=original_stem,
            audio_filename=destination_path.name,
            audio_path=str(destination_path),
            duration_seconds=0.0,
            status="UPLOADED"
        )
        db.add(meeting)
        db.commit()
        db.refresh(meeting)

        return {
            "status": "success",
            "message": f"Upload file thành công vào thư mục của {safe_folder_name}!",
            "data": {
                "meeting_id": meeting.id,
                "user_id": meeting.user_id,
                "username": safe_folder_name,
                "title": meeting.title,
                "filename": destination_path.name,
                "saved_path": str(destination_path),
                "relative_path": f"storage/{safe_folder_name}/{destination_path.name}",
                "audio_url": f"/api/storage/{safe_folder_name}/{destination_path.name}",
                "extension": file_ext,
                "size_mb": file_size_mb,
                "db_status": meeting.status
            }
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi khi lưu file hoặc ghi vào MySQL: {str(e)}"
        )
    finally:
        file.file.close()


def get_user_meetings(db: Session, user_id: int) -> dict:
    """Lấy danh sách các cuộc họp thuộc quyền sở hữu của user."""
    meetings = db.query(Meeting).filter(Meeting.user_id == user_id).order_by(Meeting.id.desc()).all()
    return {
        "status": "success",
        "data": [
            {
                "id": m.id,
                "title": m.title,
                "filename": m.audio_filename,
                "status": m.status,
                "created_at": m.created_at.strftime("%d/%m/%Y %H:%M") if m.created_at else None
            }
            for m in meetings
        ]
    }


def get_meeting_detail(db: Session, meeting_id: int) -> dict:
    """Lấy chi tiết cuộc họp, kèm các đoạn hội thoại (segments) và đầu việc (actions)."""
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")
    
    audio_path_obj = Path(meeting.audio_path)
    try:
        rel_path = audio_path_obj.relative_to(STORAGE_DIR).as_posix()
        audio_url = f"/api/storage/{rel_path}"
    except Exception:
        audio_url = None

    return {
        "status": "success",
        "data": {
            "id": meeting.id,
            "user_id": meeting.user_id,
            "title": meeting.title,
            "filename": meeting.audio_filename,
            "audio_url": audio_url,
            "duration_seconds": meeting.duration_seconds,
            "status": meeting.status,
            "summary": meeting.summary,
            "error_message": meeting.error_message,
            "created_at": meeting.created_at.strftime("%Y-%m-%d %H:%M:%S") if meeting.created_at else None,
            "segments": [
                {
                    "id": s.id,
                    "sequence_order": s.sequence_order,
                    "start": s.start_time,
                    "end": s.end_time,
                    "speaker": s.speaker,
                    "text": s.text
                }
                for s in meeting.segments
            ],
            "actions": [
                {
                    "id": a.id,
                    "assignee": a.assignee,
                    "task": a.task_description,
                    "deadline_raw": a.deadline_raw,
                    "deadline_date": str(a.deadline_date) if a.deadline_date else None,
                    "status": a.status
                }
                for a in meeting.action_items
            ]
        }
    }


def create_action_item_manual(db: Session, meeting_id: int, req: ActionItemCreateRequest) -> dict:
    """Thêm một công việc thủ công vào cuộc họp."""
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc họp.")

    d_date = None
    if req.deadline_date:
        try:
            d_date = datetime.strptime(req.deadline_date, "%Y-%m-%d").date()
        except Exception:
            d_date = None

    item = ActionItem(
        meeting_id=meeting.id,
        assignee=req.assignee.strip() if req.assignee else "Chưa phân công",
        task_description=req.task.strip(),
        deadline_raw=req.deadline_raw,
        deadline_date=d_date,
        status=req.status or "TODO"
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {
        "status": "success",
        "message": "Đã thêm công việc thành công!",
        "data": {
            "id": item.id,
            "assignee": item.assignee,
            "task": item.task_description,
            "deadline_raw": item.deadline_raw,
            "deadline_date": str(item.deadline_date) if item.deadline_date else None,
            "status": item.status
        }
    }


def update_action_item_detail(db: Session, action_id: int, req: ActionItemUpdateRequest) -> dict:
    """Cập nhật thông tin công việc (người phụ trách, nội dung, deadline, trạng thái)."""
    item = db.query(ActionItem).filter(ActionItem.id == action_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy công việc.")

    if req.assignee is not None:
        item.assignee = req.assignee.strip()
    if req.task is not None:
        item.task_description = req.task.strip()
    if req.deadline_raw is not None:
        item.deadline_raw = req.deadline_raw.strip()
    if req.deadline_date is not None:
        if req.deadline_date:
            try:
                item.deadline_date = datetime.strptime(req.deadline_date, "%Y-%m-%d").date()
            except Exception:
                pass
        else:
            item.deadline_date = None
    if req.status is not None:
        item.status = req.status

    db.commit()
    db.refresh(item)
    return {
        "status": "success",
        "message": "Đã cập nhật công việc thành công!",
        "data": {
            "id": item.id,
            "assignee": item.assignee,
            "task": item.task_description,
            "deadline_raw": item.deadline_raw,
            "deadline_date": str(item.deadline_date) if item.deadline_date else None,
            "status": item.status
        }
    }


def delete_action_item_detail(db: Session, action_id: int) -> dict:
    """Xóa một công việc."""
    item = db.query(ActionItem).filter(ActionItem.id == action_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy công việc.")
    db.delete(item)
    db.commit()
    return {"status": "success", "message": "Đã xóa công việc thành công."}

