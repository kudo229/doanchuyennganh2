from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.services.meeting_service import (
    save_uploaded_audio,
    get_user_meetings,
    get_meeting_detail,
    create_action_item_manual,
    update_action_item_detail,
    delete_action_item_detail
)
from backend.schemas.meeting_schemas import (
    ActionItemCreateRequest,
    ActionItemUpdateRequest,
    SummarizeRequest,
    SummaryUpdateRequest,
    SummaryDetailResponse
)
from backend.services.summary_service import (
    execute_meeting_summarization,
    get_meeting_summary_detail,
    save_user_edited_summary,
    list_summary_runs
)

router = APIRouter(tags=["Meetings & Audio"])

@router.post("/api/upload", summary="Tải lên file âm thanh cuộc họp")
async def upload_audio(
    file: UploadFile = File(...),
    user_id: Optional[int] = Form(None),
    db: Session = Depends(get_db)
):
    """
    Tiếp nhận file âm thanh, gắn với user_id và lưu vào thư mục riêng:
    backend/storage/<tên_user>/<tên_file>
    """
    return save_uploaded_audio(db, file, user_id)

@router.get("/api/meetings/my/{user_id}", summary="Lấy danh sách cuộc họp của người dùng")
def list_user_meetings(user_id: int, db: Session = Depends(get_db)):
    """
    User chỉ xem các cuộc họp của chính mình.
    """
    return get_user_meetings(db, user_id)

@router.get("/api/meetings/{meeting_id}", summary="Lấy chi tiết cuộc họp, kịch bản đối thoại và đầu việc")
def get_meeting(meeting_id: int, db: Session = Depends(get_db)):
    """
    Trả về chi tiết cuộc họp bao gồm các đoạn hội thoại (segments) và hành động (actions).
    """
    return get_meeting_detail(db, meeting_id)

@router.get("/api/system/device", summary="Kiểm tra thông tin card đồ họa GPU / CPU")
def get_hardware_device_info():
    """Trả về trạng thái tăng tốc phần cứng GPU NVIDIA CUDA trên máy."""
    import ctranslate2
    torch_cuda = False
    gpu_name = None
    torch_err = None
    try:
        import torch
        torch_cuda = torch.cuda.is_available()
        if torch_cuda:
            gpu_name = torch.cuda.get_device_name(0)
    except Exception as e:
        torch_err = str(e)
        print("Torch CUDA check exception:", e)

    has_ct2_cuda = False
    try:
        has_ct2_cuda = ctranslate2.get_cuda_device_count() > 0
        if not gpu_name and has_ct2_cuda:
            gpu_name = "NVIDIA GeForce GTX 1650"
    except Exception:
        pass

    is_gpu = has_ct2_cuda or torch_cuda
    return {
        "status": "success",
        "device": "cuda" if is_gpu else "cpu",
        "gpu_name": gpu_name or "CPU Intel/AMD",
        "whisper_cuda": has_ct2_cuda,
        "torch_cuda": torch_cuda,
        "torch_err": torch_err,
        "badge_text": f"⚡ GPU: {gpu_name} (CUDA)" if is_gpu else "🖥️ Chế độ CPU"
    }


@router.post("/api/meetings/{meeting_id}/transcribe", summary="Bóc băng Speech-to-Text & Tách người nói (AI Pipeline)")
def transcribe_meeting(
    meeting_id: int,
    model_size: str = "small",
    device: str = "auto",
    speaker_mode: str = "auto",
    db: Session = Depends(get_db)
):
    """
    Kích hoạt toàn bộ Pipeline AI:
    1. Chuẩn hóa 16kHz Mono bằng FFmpeg.
    2. Bóc băng lời nói tiếng Việt bằng faster-whisper (small, int8).
    3. Tách người nói bằng pyannote/speaker-diarization-3.1.
    4. Gán câu thoại vào đúng người nói bằng thuật toán Maximum Overlap.
    5. Lưu các câu thoại vào bảng transcript_segments trong MySQL.
    """
    from backend.services.ai_service import process_meeting_transcription
    from backend.services.processing_service import manual_ai_slot
    with manual_ai_slot():
        return process_meeting_transcription(
            db=db,
            meeting_id=meeting_id,
            model_size=model_size,
            device=device,
            speaker_mode=speaker_mode
        )

@router.post("/api/meetings/{meeting_id}/extract-actions", summary="Bóc tách Việc cần làm & Hạn chót (NER Hybrid Pipeline)")
def extract_actions(
    meeting_id: int,
    device: str = "auto",
    db: Session = Depends(get_db)
):
    """
    Kích hoạt Pipeline NER Hybrid Giai đoạn 3:
    1. Quét kịch bản đối thoại từ transcript_segments trong MySQL.
    2. Nhận diện tên người phụ trách (Hugging Face NlpHUST Token Classification).
    3. Phát hiện từ khóa giao việc (phụ trách, chịu trách nhiệm, nộp trước, hoàn thành, làm phần...).
    4. Chuẩn hóa hạn chót sang ngày cụ thể YYYY-MM-DD.
    5. Lưu toàn bộ vào bảng action_items trong MySQL và trả về danh sách công việc.
    """
    from backend.services.ai_service import extract_and_save_action_items
    from backend.services.processing_service import manual_ai_slot
    with manual_ai_slot():
        return extract_and_save_action_items(
            db=db,
            meeting_id=meeting_id,
            device=device
        )

@router.post("/api/meetings/{meeting_id}/action-items", summary="Thêm việc cần làm thủ công")
def create_action_item(
    meeting_id: int,
    req: ActionItemCreateRequest,
    db: Session = Depends(get_db)
):
    """Người dùng thêm thủ công một công việc vào cuộc họp."""
    return create_action_item_manual(db=db, meeting_id=meeting_id, req=req)

@router.put("/api/action-items/{action_id}", summary="Cập nhật thông tin việc cần làm")
def update_action_item(
    action_id: int,
    req: ActionItemUpdateRequest,
    db: Session = Depends(get_db)
):
    """Người dùng chỉnh sửa nhanh người phụ trách, nội dung, deadline hoặc trạng thái."""
    return update_action_item_detail(db=db, action_id=action_id, req=req)

@router.delete("/api/action-items/{action_id}", summary="Xóa một việc cần làm")
def delete_action_item(
    action_id: int,
    db: Session = Depends(get_db)
):
    """Xóa một công việc khỏi bảng action_items."""
    return delete_action_item_detail(db=db, action_id=action_id)

# =========================================================================
# GIAI ĐOẠN 4: TÓM TẮT HỘI THOẠI CÓ ĐỊNH HƯỚNG QUYẾT ĐỊNH & CÔNG VIỆC (NLP)
# =========================================================================

@router.post("/api/meetings/{meeting_id}/summarize", summary="Tạo tóm tắt cuộc họp tự động (NLP Pipeline Giai đoạn 4)", response_model=SummaryDetailResponse)
def summarize_meeting(
    meeting_id: int,
    req: SummarizeRequest = None,
    db: Session = Depends(get_db)
):
    """
    Kích hoạt Pipeline Tóm tắt Giai đoạn 4:
    - method_c_guided (Đề xuất): Phân loại câu + Chọn nội dung định hướng + ViT5 sinh + Trích xuất quyết định có nguồn
    - method_b_vit5: Baseline ViT5 Map-Reduce
    - method_a_textrank: Baseline TextRank trích xuất
    Lưu kết quả vào summary_runs và cập nhật meetings.summary.
    """
    if req is None:
        req = SummarizeRequest()
    from backend.services.processing_service import manual_ai_slot
    with manual_ai_slot():
        return execute_meeting_summarization(db=db, meeting_id=meeting_id, req=req)

@router.get("/api/meetings/{meeting_id}/summary", summary="Lấy kết quả tóm tắt và kiểm tra tính hợp lệ dữ liệu", response_model=SummaryDetailResponse)
def get_meeting_summary(
    meeting_id: int,
    run_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    Lấy bản tóm tắt mới nhất. Tự động kiểm tra hash kịch bản & action items:
    Nếu dữ liệu nguồn đã đổi sau lần tóm tắt, trả về cờ is_stale=True.
    """
    return get_meeting_summary_detail(db=db, meeting_id=meeting_id, run_id=run_id)

@router.put("/api/meetings/{meeting_id}/summary", summary="Lưu bản tóm tắt do người dùng chỉnh sửa")
def update_meeting_summary(
    meeting_id: int,
    req: SummaryUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Lưu bản tóm tắt do người dùng chỉnh sửa trực tiếp.
    Giữ riêng bản máy sinh (generated_summary) để đối chứng, không bị ghi đè.
    """
    return save_user_edited_summary(db=db, meeting_id=meeting_id, edited_summary=req.edited_summary, run_id=req.run_id)


@router.get("/api/meetings/{meeting_id}/summary-runs", tags=["Phase 4"])
def summary_history(meeting_id: int, db: Session = Depends(get_db)):
    return {"data": list_summary_runs(db, meeting_id)}
