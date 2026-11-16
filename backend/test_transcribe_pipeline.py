from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend.core.database import SessionLocal
from backend.models.meeting import Meeting
from backend.models.transcript import TranscriptSegment
from backend.models.user import User

client = TestClient(app)

def run_pipeline_test():
    print("=" * 60)
    print("KIỂM THỬ TOÀN DIỆN: PIPELINE BÓC BĂNG & TÁCH NGƯỜI NÓI (API -> MYSQL)")
    print("=" * 60)

    # 1. Chuẩn bị file âm thanh mẫu
    sample_file = Path("venv/Lib/site-packages/pyannote/audio/sample/sample.wav").resolve()
    assert sample_file.exists(), f"Không tìm thấy file mẫu: {sample_file}"

    # 2. Tạo một Meeting record trong MySQL để test
    db = SessionLocal()
    user = db.query(User).filter(User.username == "admin").first()
    user_id = user.id if user else None

    test_meeting = Meeting(
        user_id=user_id,
        title="Cuộc họp đàm phán mẫu",
        audio_filename="sample.wav",
        audio_path=str(sample_file),
        duration_seconds=30.0,
        status="UPLOADED"
    )
    db.add(test_meeting)
    db.commit()
    db.refresh(test_meeting)
    meeting_id = test_meeting.id
    db.close()

    print(f"1. Đã tạo cuộc họp test #{meeting_id} trong MySQL với trạng thái 'UPLOADED'.")

    # 3. Gọi API POST /api/meetings/{id}/transcribe
    print(f"\n2. Đang gọi API POST /api/meetings/{meeting_id}/transcribe...")
    resp = client.post(f"/api/meetings/{meeting_id}/transcribe?model_size=small&device=cpu")
    print(f"   Mã phản hồi HTTP: {resp.status_code}")
    assert resp.status_code == 200, f"API thất bại: {resp.text}"

    resp_json = resp.json()
    data = resp_json.get("data", {})
    print(f"   ✓ Trạng thái Meeting: {data.get('status')}")
    print(f"   ✓ Số lượng người nói: {data.get('num_speakers')} ({data.get('speakers')})")
    print(f"   ✓ Tổng số câu thoại đã bóc băng: {data.get('total_segments')}")

    # 4. Kiểm tra dữ liệu được ghi vào bảng transcript_segments trong MySQL
    print(f"\n3. Kiểm tra trực tiếp bảng 'transcript_segments' trong MySQL...")
    db = SessionLocal()
    db_meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    assert db_meeting.status == "COMPLETED"
    
    saved_segments = (
        db.query(TranscriptSegment)
        .filter(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.sequence_order.asc())
        .all()
    )
    print(f"   ✓ Số dòng trong bảng transcript_segments: {len(saved_segments)}")
    assert len(saved_segments) > 0, "Bảng transcript_segments không được để trống!"

    print("\nChi tiết các câu thoại lưu trong MySQL:")
    for s in saved_segments[:5]:
        print(f"   [{s.start_time:05.2f}s -> {s.end_time:05.2f}s] [{s.speaker}]: {s.text}")

    db.close()

    # 5. Gọi API GET /api/meetings/{id} kiểm tra giao diện đọc
    print(f"\n4. Gọi API GET /api/meetings/{meeting_id}...")
    resp_get = client.get(f"/api/meetings/{meeting_id}")
    assert resp_get.status_code == 200
    get_data = resp_get.json()["data"]
    assert get_data["id"] == meeting_id
    assert get_data["status"] == "COMPLETED"
    assert len(get_data["segments"]) == len(saved_segments)
    print(f"   ✓ API GET trả về đầy đủ {len(get_data['segments'])} câu thoại cùng mốc thời gian!")

    print("\n🎉 TOÀN BỘ 3 YÊU CẦU ĐÃ HOÀN THÀNH VÀ ĐẠT 100% TIÊU CHUẨN!")

if __name__ == "__main__":
    run_pipeline_test()

