import os
from typing import Dict, Any, Union, Optional, List
from pathlib import Path
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.pipeline.stt import transcribe, get_whisper_model
from backend.pipeline.diarization import diarize, get_diarization_pipeline
from backend.pipeline.aligner import align_segments_with_speakers
from backend.pipeline.audio_utils import convert_to_wav_16k_mono, get_audio_duration

from datetime import date
from backend.models.meeting import Meeting
from backend.models.transcript import TranscriptSegment, ActionItem
from backend.pipeline.hybrid_extractor import extract_action_items_from_segments


def speech_to_text(
    audio_path: Union[str, Path],
    model_size: str = "small",
    device: Optional[str] = "auto",
    compute_type: Optional[str] = None,
    language: str = "vi"
) -> Dict[str, Any]:
    """
    Nghiệp vụ bóc băng âm thanh cuộc họp sang văn bản.
    Tự động kích hoạt GPU CUDA nếu có, tối ưu thời gian xử lý.
    """
    return transcribe(
        audio_path=audio_path,
        model_size=model_size,
        device=device,
        compute_type=compute_type,
        language=language,
        beam_size=5,
        word_timestamps=True,
        vad_filter=True
    )


def speaker_diarization(
    audio_path: Union[str, Path],
    num_speakers: Optional[int] = None,
    min_speakers: Optional[int] = None,
    max_speakers: Optional[int] = None,
    device: Optional[str] = None
) -> Dict[str, Any]:
    """
    Nghiệp vụ tách và phân đoạn người nói trong cuộc họp bằng pyannote.
    """
    return diarize(
        audio_path=audio_path,
        num_speakers=num_speakers,
        min_speakers=min_speakers,
        max_speakers=max_speakers,
        device=device
    )


def process_meeting_transcription(
    db: Session,
    meeting_id: int,
    model_size: str = "small",
    device: str = "auto",
    speaker_mode: str = "auto",
    progress_callback=None
) -> Dict[str, Any]:
    """
    Toàn bộ quy trình AI Giai đoạn 2:
    1. Lấy thông tin cuộc họp và kiểm tra file âm thanh.
    2. Cập nhật trạng thái 'PROCESSING'.
    3. Chuẩn hóa file về 16kHz Mono WAV (FFmpeg).
    4. Bóc băng văn bản (Tự động ưu tiên GPU CUDA qua faster-whisper float16).
    5. Tách người nói (pyannote/speaker-diarization-3.1).
    6. Chạy thuật toán Alignment (Maximum Overlap) gán từng câu thoại cho Người nói A, Người nói B...
    7. Lưu toàn bộ câu thoại vào bảng 'transcript_segments' trong MySQL.
    8. Cập nhật trạng thái cuộc họp thành 'COMPLETED' và trả về kết quả.
    """
    # 1. Kiểm tra cuộc họp trong CSDL
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy cuộc họp #{meeting_id}")

    def report(stage,message):
        if progress_callback:progress_callback(stage,message)

    # Nhận diện GPU CUDA có sẵn trên máy
    import ctranslate2
    has_ct2_cuda = False
    try:
        has_ct2_cuda = ctranslate2.get_cuda_device_count() > 0
    except Exception:
        has_ct2_cuda = False

    import torch
    has_torch_cuda = torch.cuda.is_available() if torch else False

    # Xác định thiết bị tối ưu cho từng mô hình
    if device == "cpu":
        stt_device = "cpu"
        diar_device = "cpu"
    elif device == "cuda":
        stt_device = "cuda" if has_ct2_cuda else "cpu"
        diar_device = "cuda" if has_torch_cuda else "cpu"
    else:  # "auto"
        stt_device = "cuda" if has_ct2_cuda else "cpu"
        diar_device = "cuda" if has_torch_cuda else "cpu"

    stt_compute = "float16" if stt_device == "cuda" else "int8"
    gpu_tag = " [⚡ GPU CUDA]" if stt_device == "cuda" else " [🖥️ CPU]"

    if stt_device == 'cpu' or diar_device == 'cpu':
        torch.set_num_threads(max(1,int(os.getenv('MEETING_AI_CPU_THREADS','4'))))

    audio_file = Path(meeting.audio_path)
    if not audio_file.exists():
        raise HTTPException(status_code=400, detail=f"Không tìm thấy file âm thanh trên đĩa: {audio_file}")

    # 2. Cập nhật trạng thái PROCESSING
    meeting.status = "PROCESSING"
    meeting.error_message = None
    db.commit()

    try:
        report('normalize','Chuẩn hóa âm thanh.')
        # 3. Chuẩn hóa âm thanh về 16kHz Mono WAV
        print(f"-> [Meeting #{meeting_id}] Bắt đầu chuẩn hóa âm thanh...")
        wav_path = convert_to_wav_16k_mono(audio_file)
        duration_sec = get_audio_duration(wav_path)

        report('asr', f"Đang bóc băng bằng Faster-Whisper{gpu_tag}...")
        # 4. Bóc băng Speech-to-Text (faster-whisper)
        print(f"-> [Meeting #{meeting_id}] Đang bóc băng tiếng Việt bằng faster-whisper (device={stt_device}, compute={stt_compute})...")
        stt_result = speech_to_text(
            audio_path=wav_path,
            model_size=model_size,
            device=stt_device,
            compute_type=stt_compute,
            language="vi"
        )
        transcript_segments = stt_result.get("segments", [])

        diar_tag = " [⚡ GPU CUDA]" if diar_device == "cuda" else " [🖥️ CPU]"
        report('diarization', f"Đang nhận diện người nói{diar_tag}...")
        # 5. Tách người nói Speaker Diarization (pyannote.audio)
        print(f"-> [Meeting #{meeting_id}] Đang nhận diện người nói bằng pyannote.audio (device={diar_device})...")
        if speaker_mode == 'single':
            diar_result={'turns':[{'start':0.0,'end':duration_sec,'speaker':'Người nói A'}],
                'num_speakers':1,'speakers':['Người nói A']}
        else:
            diar_result = speaker_diarization(audio_path=wav_path, device=diar_device)
        diar_turns = diar_result.get("turns", [])

        report('alignment','Ghép câu thoại với người nói.')
        # 6. Thuật toán Maximum Overlap Alignment
        print(f"-> [Meeting #{meeting_id}] Đang ghép câu thoại vào người nói (Maximum Overlap)...")
        aligned_dialogue = align_segments_with_speakers(
            transcript_segments=transcript_segments,
            diarization_turns=diar_turns,
            default_speaker="Người nói A"
        )

        report('save','Lưu bản chép lời.')
        # 7. Lưu các đoạn hội thoại vào bảng transcript_segments trong MySQL
        print(f"-> [Meeting #{meeting_id}] Đang lưu {len(aligned_dialogue)} câu thoại vào MySQL...")
        
        # Xóa các segment cũ nếu bóc băng lại cuộc họp
        db.query(TranscriptSegment).filter(TranscriptSegment.meeting_id == meeting.id).delete()

        for seg in aligned_dialogue:
            db_segment = TranscriptSegment(
                meeting_id=meeting.id,
                speaker=seg["speaker"],
                start_time=seg["start"],
                end_time=seg["end"],
                text=seg["text"],
                sequence_order=seg["sequence_order"]
            )
            db.add(db_segment)

        # 8. Cập nhật trạng thái hoàn thành cho Meeting
        meeting.duration_seconds = duration_sec or stt_result.get("duration", 0.0)
        meeting.status = "COMPLETED"
        meeting.error_message = None
        db.commit()
        db.refresh(meeting)

        print(f"✓ [Meeting #{meeting_id}] Xử lý hoàn tất thành công!")

        # Trả về kết quả hoàn chỉnh
        saved_segments = [
            {
                "id": s.id,
                "speaker": s.speaker,
                "start": s.start_time,
                "end": s.end_time,
                "text": s.text,
                "sequence_order": s.sequence_order
            }
            for s in meeting.segments
        ]

        return {
            "status": "success",
            "message": "Bóc băng và tách người nói thành công!",
            "data": {
                "meeting_id": meeting.id,
                "title": meeting.title,
                "status": meeting.status,
                "duration_seconds": meeting.duration_seconds,
                "num_speakers": diar_result.get("num_speakers", 1),
                "speakers": diar_result.get("speakers", ["Người nói A"]),
                "speaker_time_stats": diar_result.get("speaker_time_stats", {}),
                "total_segments": len(saved_segments),
                "segments": saved_segments
            }
        }

    except Exception as e:
        db.rollback()
        # Đánh dấu trạng thái lỗi
        try:
            meeting.status = "FAILED"
            meeting.error_message = str(e)
            db.commit()
        except Exception:
            pass
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi trong quá trình bóc băng & tách người nói: {str(e)}"
        )


def extract_and_save_action_items(
    db: Session,
    meeting_id: int,
    device: str = "auto"
) -> Dict[str, Any]:
    """
    Toàn bộ quy trình AI Giai đoạn 3 (NER Hybrid + Database Persistence):
    1. Kiểm tra cuộc họp và lấy kịch bản đối thoại từ bảng transcript_segments trong MySQL.
    2. Chạy pipeline NER Hybrid (NlpHUST Token Classification + Temporal Parser).
    3. Bóc tách người nhận việc (Assignee), nội dung công việc và hạn chót (YYYY-MM-DD).
    4. Xóa các action_items cũ nếu bóc tách lại.
    5. Lưu toàn bộ danh sách công việc vào bảng 'action_items' trong MySQL.
    6. Trả về kết quả hoàn chỉnh để hiển thị lên bảng Web UI.
    """
    import torch
    ner_device = "cuda" if (device in ("auto", "cuda") and torch and torch.cuda.is_available()) else "cpu"
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy cuộc họp #{meeting_id}")

    db_segments = (
        db.query(TranscriptSegment)
        .filter(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.sequence_order.asc())
        .all()
    )

    if not db_segments:
        raise HTTPException(
            status_code=400,
            detail="Cuộc họp chưa có kịch bản đối thoại. Vui lòng thực hiện bóc băng âm thanh trước khi bóc tách việc cần làm."
        )

    # Chuyển đổi sang list dict
    segments_data = [
        {
            "id": s.id,
            "speaker": s.speaker,
            "start": s.start_time,
            "end": s.end_time,
            "text": s.text,
            "sequence_order": s.sequence_order
        }
        for s in db_segments
    ]

    base_date = meeting.created_at.date() if meeting.created_at else date.today()

    print(f"-> [Meeting #{meeting_id}] Bắt đầu bóc tách Action Items (NER Hybrid, device={ner_device}) với {len(segments_data)} câu thoại...")
    extracted_actions = extract_action_items_from_segments(
        segments=segments_data,
        base_date=base_date,
        device=ner_device
    )

    try:
        # Xóa các ActionItem cũ nếu bóc tách lại
        db.query(ActionItem).filter(ActionItem.meeting_id == meeting.id).delete()

        saved_actions = []
        for item in extracted_actions:
            db_item = ActionItem(
                meeting_id=meeting.id,
                assignee=item["assignee"] or "Chưa phân công",
                task_description=item["task_description"],
                deadline_raw=item.get("deadline_raw"),
                deadline_date=item.get("deadline_date"),
                status="TODO"
            )
            db.add(db_item)
            saved_actions.append(db_item)

        db.commit()

        # Refresh để lấy id mới
        for act in saved_actions:
            db.refresh(act)

        print(f"✓ [Meeting #{meeting_id}] Đã lưu {len(saved_actions)} công việc vào bảng action_items trong MySQL!")

        return {
            "status": "success",
            "message": f"Bóc tách thành công {len(saved_actions)} việc cần làm!",
            "data": {
                "meeting_id": meeting.id,
                "title": meeting.title,
                "total_actions": len(saved_actions),
                "actions": [
                    {
                        "id": act.id,
                        "assignee": act.assignee,
                        "task": act.task_description,
                        "deadline_raw": act.deadline_raw,
                        "deadline_date": act.deadline_date.strftime("%Y-%m-%d") if act.deadline_date else None,
                        "status": act.status,
                        "created_at": act.created_at.strftime("%d/%m/%Y %H:%M") if act.created_at else None
                    }
                    for act in saved_actions
                ]
            }
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi khi lưu Action Items vào MySQL: {str(e)}"
        )
